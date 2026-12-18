/* CXL course map. Order follows a beginner learning path, not spec chapter order.
 * Spec references are to Compute Express Link Specification Revision 3.2 (October 2024). */
window.COURSE = {
  site: 'cxl',
  title: { zh: 'CXL 規格導讀', en: 'CXL Spec Guide' },
  specRev: 'Rev 3.2',
  stages: [
    {
      title: { zh: '第一階段：為什麼與是什麼', en: 'Stage 1: Why and what' },
      desc: { zh: 'CXL 要解決的問題、三種裝置類型與三個協定，以及軟體如何發現 CXL 裝置。', en: 'The problem CXL solves, the three device types and three protocols, and how software discovers CXL devices.' },
      chapters: [
        { id: '00', slug: '00-why-cxl', mins: 30, spec: '§1.4–1.6',
          title: { zh: '為什麼需要 CXL', en: 'Why CXL exists' },
          summary: { zh: '記憶體牆、快取一致性、加速器與記憶體擴充；CXL 如何建立在 PCIe 實體層之上（Flex Bus）。', en: 'The memory wall, cache coherency, accelerators and memory expansion; how CXL rides on the PCIe PHY (Flex Bus).' } },
        { id: '01', slug: '01-device-types-protocols', mins: 40, spec: '§2.1–2.3, Ch 3',
          title: { zh: '三種裝置、三個協定', en: 'Three device types, three protocols' },
          summary: { zh: 'Type 1/2/3 與 CXL.io/.cache/.mem 的對應；HDM-H、HDM-D、HDM-DB 是什麼。', en: 'How Type 1/2/3 map to CXL.io/.cache/.mem; what HDM-H, HDM-D and HDM-DB mean.' } },
        { id: '02', slug: '02-enumeration-registers', mins: 45, spec: '§3.1, 8.1–8.2, 9.10–9.12',
          title: { zh: 'CXL.io、列舉與暫存器', en: 'CXL.io, enumeration & registers' },
          summary: { zh: 'CXL.io 就是 PCIe；DVSEC、Register Locator、Component Registers；RCD 與 VH 兩種列舉模型。', en: 'CXL.io is PCIe; DVSECs, the Register Locator, component registers; RCD vs VH enumeration models.' } }
      ]
    },
    {
      title: { zh: '第二階段：協定核心', en: 'Stage 2: Protocol core' },
      desc: { zh: '快取一致性、記憶體存取、HDM 位址解碼，以及三個協定如何共用一條 Link。', en: 'Coherency, memory access, HDM address decoding, and how three protocols share one link.' },
      chapters: [
        { id: '03', slug: '03-cxl-cache', mins: 50, spec: '§3.2, 3.4',
          title: { zh: 'CXL.cache：裝置快取主機記憶體', en: 'CXL.cache: devices caching host memory' },
          summary: { zh: 'D2H/H2D 通道、MESI、Snoop；裝置如何一致地快取主機記憶體。', en: 'D2H/H2D channels, MESI and snoops: how a device coherently caches host memory.' } },
        { id: '04', slug: '04-cxl-mem', mins: 50, spec: '§3.3, 3.5–3.6',
          title: { zh: 'CXL.mem：主機存取裝置記憶體', en: 'CXL.mem: host access to device memory' },
          summary: { zh: 'M2S/S2M 訊息、MemRd/MemWr、MetaData、Back-Invalidate（BI）與典型交易流程。', en: 'M2S/S2M messages, MemRd/MemWr, metadata, Back-Invalidate (BI) and typical flows.' } },
        { id: '05', slug: '05-hdm-decoders', mins: 45, spec: '§9.13, 8.2.4',
          title: { zh: 'HDM Decoder 與 Interleave', en: 'HDM decoders & interleaving' },
          summary: { zh: '從 HPA 到 DPA：CFMWS、Host Bridge/Switch/Device 三級解碼與交錯（interleave）計算。', en: 'From HPA to DPA: CFMWS, host-bridge/switch/device decoding and interleave arithmetic.' } },
        { id: '06', slug: '06-link-layer-flits', mins: 50, spec: 'Ch 4, 5, 6',
          title: { zh: 'Link Layer、Flit、ARB/MUX 與 Flex Bus', en: 'Link layer, flits, ARB/MUX & Flex Bus' },
          summary: { zh: '68B 與 256B Flit、Slot 與重送、ARB/MUX 的 vLSM，以及 PCIe/CXL 模式協商。', en: '68B vs 256B flits, slots and retry, ARB/MUX vLSMs, and PCIe/CXL mode negotiation.' } }
      ]
    },
    {
      title: { zh: '第三階段：系統與擴展', en: 'Stage 3: Systems & scale-out' },
      desc: { zh: 'Switch、記憶體池化與共享、Type 3 記憶體裝置管理，以及開機、重置與電源。', en: 'Switches, memory pooling and sharing, Type 3 device management, boot, reset and power.' },
      chapters: [
        { id: '07', slug: '07-switching-pooling-fabric', mins: 55, spec: '§2.4–2.8, Ch 7',
          title: { zh: 'Switch、Pooling 與 Fabric', en: 'Switching, pooling & fabric' },
          summary: { zh: 'VCS/vPPB、MLD 與 LD、Fabric Manager、Multi-Headed Device、G-FAM 與 Port Based Routing。', en: 'VCS/vPPB, MLDs and LDs, the Fabric Manager, multi-headed devices, G-FAM and port-based routing.' } },
        { id: '08', slug: '08-memory-device', mins: 45, spec: '§8.2.8–8.2.10, 9.13.3',
          title: { zh: 'Type 3 記憶體裝置管理', en: 'Managing Type 3 memory devices' },
          summary: { zh: 'Mailbox 與命令集、CDAT、事件紀錄、Poison 管理與 Dynamic Capacity Device（DCD）。', en: 'Mailboxes and command sets, CDAT, event records, poison management and Dynamic Capacity Devices (DCD).' } },
        { id: '09', slug: '09-reset-init-pm', mins: 40, spec: '§9.1–9.9, Ch 10',
          title: { zh: '開機、Reset、GPF 與電源管理', en: 'Boot, reset, GPF & power management' },
          summary: { zh: 'CXL 開機流程、各種 Reset、Global Persistent Flush、Hot-Plug 與省電狀態。', en: 'CXL boot flow, resets, Global Persistent Flush, hot-plug and power states.' } }
      ]
    },
    {
      title: { zh: '第四階段：可靠性、安全與演進', en: 'Stage 4: Reliability, security & evolution' },
      desc: { zh: 'RAS、IDE 與 TSP 機密運算，以及 CXL 1.1 到 3.2 的演進。', en: 'RAS, IDE and TSP confidential computing, and the evolution from CXL 1.1 to 3.2.' },
      chapters: [
        { id: '10', slug: '10-ras', mins: 40, spec: 'Ch 12',
          title: { zh: 'RAS：錯誤處理、Viral 與 Poison', en: 'RAS: errors, viral & poison' },
          summary: { zh: 'CXL 錯誤分類與回報、Viral 與 Poison 的差別、Isolation 與錯誤注入。', en: 'CXL error classes and reporting, viral vs poison, isolation and error injection.' } },
        { id: '11', slug: '11-security', mins: 45, spec: 'Ch 11',
          title: { zh: '安全性：IDE 與 TSP', en: 'Security: IDE & TSP' },
          summary: { zh: 'CXL.cachemem IDE、金鑰管理 CXL_IDE_KM，以及讓機密 VM 使用 CXL 記憶體的 TSP。', en: 'CXL.cachemem IDE, CXL_IDE_KM key management, and TSP for confidential VMs using CXL memory.' } },
        { id: '12', slug: '12-versions-perf-compliance', mins: 45, spec: 'Revision History, Ch 6, 13, 14',
          title: { zh: '版本演進、效能與符合性測試', en: 'Versions, performance & compliance' },
          summary: { zh: 'CXL 1.0 到 3.2 各版新增什麼；速率與 Flit 模式、頻寬與延遲目標、CDAT 與 CPMU；Compliance 測試與 Compliance Mode DOE；如何閱讀 CXL 規格。', en: 'What each of CXL 1.0 to 3.2 added; rates and flit modes, bandwidth and latency targets, CDAT and the CPMU; compliance testing and the Compliance Mode DOE; how to read the spec.' } }
      ]
    }
  ]
};
