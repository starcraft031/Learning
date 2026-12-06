/* PCIe course map. Order follows a beginner learning path, not spec chapter order.
 * Spec references are to PCI Express Base Specification Revision 6.4 (2025-06-05). */
window.COURSE = {
  site: 'pcie',
  title: { zh: 'PCIe 規格導讀', en: 'PCIe Spec Guide' },
  specRev: 'Base 6.4',
  stages: [
    {
      title: { zh: '第一階段：建立全貌', en: 'Stage 1: The big picture' },
      desc: { zh: '先搞清楚 PCIe 是什麼、元件怎麼連，以及軟體怎麼找到裝置。', en: 'What PCIe is, how components connect, and how software finds devices.' },
      chapters: [
        { id: '00', slug: '00-big-picture', mins: 30, spec: 'Ch 1',
          title: { zh: '全貌：一次 MMIO 讀取的旅程', en: 'Big picture: the journey of one MMIO read' },
          summary: { zh: '從 PCI 並列匯流排到序列 Link，三層架構與一個封包從 CPU 到裝置再回來的完整路徑。', en: 'From the parallel PCI bus to serial links: the three layers and the round trip of one packet.' } },
        { id: '01', slug: '01-topology-enumeration', mins: 45, spec: 'Ch 1.3, 7.1–7.5',
          title: { zh: '拓樸、BDF 與列舉', en: 'Topology, BDF & enumeration' },
          summary: { zh: 'Root Complex、Switch、Endpoint；Bus/Device/Function、ECAM、Type 0/1 Header 與 BAR sizing。', en: 'Root Complex, Switch, Endpoint; Bus/Device/Function, ECAM, Type 0/1 headers and BAR sizing.' } }
      ]
    },
    {
      title: { zh: '第二階段：三層協定', en: 'Stage 2: The three protocol layers' },
      desc: { zh: '由上而下：Transaction Layer → Data Link Layer → Physical Layer。', en: 'Top down: Transaction Layer → Data Link Layer → Physical Layer.' },
      chapters: [
        { id: '02', slug: '02-tlp', mins: 50, spec: 'Ch 2.1–2.3',
          title: { zh: 'TLP：交易層封包', en: 'TLP: Transaction Layer Packets' },
          summary: { zh: 'Request/Completion、Posted/Non-Posted、TLP Header 欄位、三種路由方式與 Flit Mode 的 header 差異。', en: 'Requests vs Completions, posted vs non-posted, header fields, three routing methods, Flit Mode headers.' } },
        { id: '03', slug: '03-flow-control-ordering', mins: 45, spec: 'Ch 2.4–2.6, 3.4',
          title: { zh: 'Flow Control 與 Ordering', en: 'Flow control & ordering' },
          summary: { zh: 'Credit 機制（PH/PD/NPH/NPD/CplH/CplD）、交易排序規則、Relaxed Ordering 與 Virtual Channel。', en: 'Credits (PH/PD/NPH/NPD/CplH/CplD), ordering rules, Relaxed Ordering and Virtual Channels.' } },
        { id: '04', slug: '04-data-link-layer', mins: 40, spec: 'Ch 3',
          title: { zh: 'Data Link Layer：可靠傳輸', en: 'Data Link Layer: reliable delivery' },
          summary: { zh: 'DLLP、Sequence Number、LCRC、ACK/NAK 與 Replay Buffer；Flit Mode 下的重送改變。', en: 'DLLPs, sequence numbers, LCRC, ACK/NAK and the replay buffer; what changes in Flit Mode.' } },
        { id: '05', slug: '05-physical-ltssm', mins: 60, spec: 'Ch 4',
          title: { zh: 'Physical Layer 與 LTSSM', en: 'Physical Layer & LTSSM' },
          summary: { zh: 'Lane/Link、8b/10b → 128b/130b → PAM4+FEC、Ordered Sets、LTSSM 狀態機與等化（Equalization）。', en: 'Lanes, 8b/10b → 128b/130b → PAM4+FEC, ordered sets, the LTSSM and equalization.' } }
      ]
    },
    {
      title: { zh: '第三階段：系統功能', en: 'Stage 3: System features' },
      desc: { zh: '讓 PCIe 在真實系統中可用的機制：中斷、錯誤處理、電源管理。', en: 'What makes PCIe usable in a real system: interrupts, errors, power.' },
      chapters: [
        { id: '06', slug: '06-interrupts', mins: 35, spec: 'Ch 6.1, 7.7.1–7.7.2',
          title: { zh: '中斷：INTx、MSI、MSI-X', en: 'Interrupts: INTx, MSI, MSI-X' },
          summary: { zh: '為什麼 MSI 只是一個 Memory Write；MSI 與 MSI-X 的能力結構與差異。', en: 'Why an MSI is just a memory write; MSI vs MSI-X capability structures.' } },
        { id: '07', slug: '07-errors-aer-reset', mins: 45, spec: 'Ch 6.2, 6.6, 7.8.4',
          title: { zh: '錯誤處理、AER 與 Reset', en: 'Errors, AER & reset' },
          summary: { zh: 'Correctable / Non-Fatal / Fatal、錯誤訊息如何上報、AER 暫存器、各種 Reset 與 DPC。', en: 'Correctable / non-fatal / fatal errors, error messages, AER registers, resets and DPC.' } },
        { id: '08', slug: '08-power-management', mins: 40, spec: 'Ch 5, 6.18',
          title: { zh: '電源管理', en: 'Power management' },
          summary: { zh: 'D-states 與 L-states、ASPM（L0s/L1）、L1 PM Substates、L2/L3 與 LTR。', en: 'D-states vs L-states, ASPM (L0s/L1), L1 PM substates, L2/L3 and LTR.' } }
      ]
    },
    {
      title: { zh: '第四階段：進階主題', en: 'Stage 4: Advanced topics' },
      desc: { zh: '虛擬化、安全性，以及從 Gen1 到 Gen8 的演進。', en: 'Virtualization, security, and the evolution from Gen1 to Gen8.' },
      chapters: [
        { id: '09', slug: '09-virtualization', mins: 50, spec: 'Ch 9, 10, 6.12, 6.13, 6.20',
          title: { zh: '虛擬化：SR-IOV、ATS、PASID、ACS', en: 'Virtualization: SR-IOV, ATS, PASID, ACS' },
          summary: { zh: 'PF/VF、ARI、位址轉譯服務、PASID 與 ACS 如何讓裝置安全地直通給 VM。', en: 'PF/VF, ARI, address translation, PASID and ACS: safely assigning devices to VMs.' } },
        { id: '10', slug: '10-security', mins: 45, spec: 'Ch 6.30–6.33, 11',
          title: { zh: '安全性：DOE、SPDM、IDE、TDISP', en: 'Security: DOE, SPDM, IDE, TDISP' },
          summary: { zh: '裝置認證、鏈路加密與 TEE-I/O：機密運算如何延伸到 PCIe 裝置。', en: 'Device attestation, link encryption and TEE-I/O: confidential computing for devices.' } },
        { id: '11', slug: '11-generations-reading-spec', mins: 35, spec: 'Ch 8, Revision History',
          title: { zh: '世代演進與如何閱讀規格', en: 'Generations & how to read the spec' },
          summary: { zh: 'Gen1→Gen8 速度與編碼對照、電氣子區塊概觀，以及閱讀 2000 頁規格的方法。', en: 'Gen1→Gen8 speeds and encodings, electrical overview, and how to navigate a 2000-page spec.' } }
      ]
    }
  ]
};
