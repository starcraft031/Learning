#!/usr/bin/env python3
"""Deterministic PCIe and CXL exercises. All devices, buffers and records are simulated."""

import argparse
from dataclasses import dataclass, field


READY = 0x1
BUSY = 0x2
DONE = 0x4
IRQ_COMPLETION = 0x1
BAR0 = 0x80000000
STATUS_OFFSET = 0x104
SOURCE_DMA = 0x1200
DESTINATION_DMA = 0x1400
WAIT_BUDGET = 3


@dataclass(frozen=True)
class Descriptor:
    source_dma: int
    destination_dma: int
    length: int


@dataclass
class CopyDevice:
    buffers: dict[int, bytearray]
    irq_masked: bool = False
    stalled: bool = False
    status: int = READY
    irq_status: int = 0
    descriptor: Descriptor | None = None
    trace: list[str] = field(default_factory=list)

    def publish(self, descriptor):
        if self.status != READY or self.descriptor is not None:
            raise RuntimeError("queue is unavailable")
        try:
            source = self.buffers[descriptor.source_dma]
            destination = self.buffers[descriptor.destination_dma]
        except KeyError as error:
            raise ValueError("DMA address is not mapped") from error
        if not 0 < descriptor.length <= min(len(source), len(destination)):
            raise ValueError("DMA length is outside its mapped buffers")
        self.descriptor = descriptor
        self.trace.append(f"descriptor: src={descriptor.source_dma:#x} dst={descriptor.destination_dma:#x} len={descriptor.length}")

    def ring_doorbell(self):
        if self.status != READY or self.descriptor is None:
            raise RuntimeError("publish a descriptor before ringing the doorbell")
        self.status = BUSY
        self.trace.append("doorbell: queue accepted work, STATUS=0x2")

    def step(self):
        if self.status != BUSY or self.stalled:
            return
        descriptor = self.descriptor
        source = self.buffers[descriptor.source_dma]
        destination = self.buffers[descriptor.destination_dma]
        destination[:descriptor.length] = source[:descriptor.length]
        self.status = READY | DONE
        self.irq_status |= IRQ_COMPLETION
        self.trace.append("device: DMA copy complete, STATUS=0x5, IRQ_STATUS=0x1")

    def irq_delivered(self):
        return self.irq_status != 0 and not self.irq_masked

    def ack_irq(self, write_value):
        self.irq_status &= ~(write_value & IRQ_COMPLETION)

    def stop(self):
        # The simulated engine stops synchronously. Real drivers must verify quiescence.
        self.status = READY
        self.descriptor = None
        self.irq_status = 0
        self.trace.append("stop: simulated engine idle; descriptor retired; IRQ clear")


def run_pcie(scenario, length=8):
    buffers = {SOURCE_DMA: bytearray(b"PCIeLAB!"), DESTINATION_DMA: bytearray(8)}
    device = CopyDevice(buffers, irq_masked=scenario == "irq-masked", stalled=scenario == "timeout")
    device.trace.append(f"probe: 0000:03:00.0 BAR0={BAR0:#x}; STATUS @{BAR0 + STATUS_OFFSET:#x}={device.status:#x}")
    device.publish(Descriptor(SOURCE_DMA, DESTINATION_DMA, length))
    device.ring_doorbell()
    for _ in range(WAIT_BUDGET):
        device.step()
        if device.status & DONE:
            break
    result = "timeout"
    if device.irq_delivered():
        device.ack_irq(IRQ_COMPLETION)
        device.trace.append("handler: completion IRQ delivered; W1C 0x1; IRQ_STATUS=0x0")
        result = "irq"
    elif device.status & DONE:
        device.trace.append("poll: DONE=1 and IRQ_STATUS=0x1, but IRQ masked")
        result = "poll"
    else:
        device.trace.append(f"deadline: {WAIT_BUDGET} ticks, STATUS={device.status:#x}, no completion")
    device.stop()
    copied = bytes(buffers[DESTINATION_DMA])
    device.trace.append(f"result: {result}, destination={copied.hex(' ')}")
    return device.trace, result, copied


@dataclass(frozen=True)
class Region:
    """One aligned region, one routing level, two endpoint DPA spaces starting at zero."""

    base: int = 0x40000000
    size: int = 0x2000
    granularity: int = 0x100
    targets: tuple[str, str] = ("memA", "memB")

    def decode(self, hpa):
        offset = hpa - self.base
        if not 0 <= offset < self.size:
            raise ValueError("HPA is outside the demo region [0x40000000, 0x40002000)")
        stripe, within = divmod(offset, self.granularity)
        local_stripe, target = divmod(stripe, len(self.targets))
        return self.targets[target], local_stripe * self.granularity + within

    def host_address(self, target, dpa):
        if not 0 <= dpa < self.size // len(self.targets):
            raise ValueError("DPA is outside the demo endpoint capacity")
        local_stripe, within = divmod(dpa, self.granularity)
        stripe = local_stripe * len(self.targets) + self.targets.index(target)
        return self.base + stripe * self.granularity + within


def run_cxl(state, offset, poison=False):
    region = Region()
    hpa = region.base + offset
    target, dpa = region.decode(hpa)
    records = ["identify: memA=0x1000 B, memB=0x1000 B; mailbox success"]
    if state == "discovered":
        return records + ["region: absent; OS: unavailable; no data access issued"]
    records.append(f"region: committed [{region.base:#010x}, {region.base + region.size:#010x}); 2-way x 256 B")
    if state == "offline":
        return records + ["OS: offline; no data access issued"]
    records.append(f"OS: online; HPA={hpa:#010x} -> {target} DPA={dpa:#x}")
    if poison:
        records.append(f"RAS fixture: {target} DPA={dpa:#x} -> HPA={region.host_address(target, dpa):#010x}; data unavailable")
    return records


def self_check():
    for scenario, expected in (("ok", "irq"), ("irq-masked", "poll"), ("timeout", "timeout")):
        _, result, data = run_pcie(scenario)
        if result != expected or data != (bytes(8) if scenario == "timeout" else b"PCIeLAB!"):
            raise AssertionError(f"unexpected PCIe result: {scenario}")
    _, _, partial = run_pcie("ok", 4)
    if partial != b"PCIe\0\0\0\0":
        raise AssertionError("partial copy must leave tail bytes unchanged")
    region = Region()
    cases = {0x0FF: ("memA", 0xFF), 0x100: ("memB", 0x0), 0x200: ("memA", 0x100),
             0x380: ("memB", 0x180), 0x480: ("memA", 0x280), 0x1FFF: ("memB", 0xFFF)}
    for offset, expected in cases.items():
        hpa = region.base + offset
        if region.decode(hpa) != expected or region.host_address(*expected) != hpa:
            raise AssertionError(f"unexpected CXL translation at {hpa:#x}")
    for outside in (region.base - 1, region.base + region.size):
        try:
            region.decode(outside)
        except ValueError:
            continue
        raise AssertionError(f"accepted an out-of-range HPA: {outside:#x}")
    print("PASS: PCIe success/masked IRQ/timeout/partial copy and CXL boundaries/round trips")


def base_int(value):
    try:
        return int(value, 0)
    except ValueError as error:
        raise argparse.ArgumentTypeError("use an integer such as 384 or 0x180") from error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    pcie = commands.add_parser("pcie", help="run a simulated copy request")
    pcie.add_argument("--scenario", choices=("ok", "irq-masked", "timeout"), default="ok")
    pcie.add_argument("--length", type=int, choices=range(1, 9), default=8)
    cxl = commands.add_parser("cxl", help="inspect a simulated Type 3 region")
    cxl.add_argument("--state", choices=("discovered", "offline", "online"), default="online")
    cxl.add_argument("--offset", type=base_int, default=0x380)
    cxl.add_argument("--poison", action="store_true", help="show a synthetic RAS record for the selected address")
    commands.add_parser("self-check", help="verify buffers, timeouts, and address boundaries")
    args = parser.parse_args()
    if args.command == "self-check":
        self_check()
        return
    try:
        if args.command == "pcie":
            trace, _, _ = run_pcie(args.scenario, args.length)
        else:
            if args.poison and args.state != "online":
                parser.error("--poison requires --state online")
            trace = run_cxl(args.state, args.offset, args.poison)
    except ValueError as error:
        parser.error(str(error))
    print("\n".join(trace))


if __name__ == "__main__":
    main()
