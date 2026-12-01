# Userspace networking: courses, labs, examinations

143 curated URLs; 75 direct document links. Kept separate from kernel-networking question traces. Prior files unchanged.

- [Course and examination index](SOURCES.md)
- [Machine-readable manifest](sources.tsv)
- [Hardest-only practical sequence](HARD-COURSE.md)
- [Local downloader](download.py)

Priority: UChicago chiTCP, Stanford CS244a MYSOCK/STCP, CMU 15-441, IITB CS744, CVUT epoll, Northeastern reliable UDP, UNSW 2026 NAT, Stanford CS110 practice final 1 and 3.

The Washington archive includes 31 final links and 34 supplementary midterm links. Finals are mixed-difficulty systems exams, not all networking-only. Midterms are retained for completeness and not part of the hard-only sequence. The 2026 autumn final was not yet held on the collection date. No answers are copied here. The archive pages themselves may link answers.

Use C/C++ on native Ubuntu. No VM, BPF or Wireshark is necessary for the custom exercises; some original course harnesses assume institution-specific systems or VM/container networks, so adaptation is required. Use loopback or a separate private NIC/router. Do not modify your primary network.

Run `python3 userspace-networking/download.py` from repository root. Direct documents and direct non-solution PDF/DOC/DOCX links discovered on archive pages are downloaded locally. This does not grant redistribution rights. No third-party document binaries have been committed; each download is logged, not guaranteed. No assignment or exam has been solved in this collection.
