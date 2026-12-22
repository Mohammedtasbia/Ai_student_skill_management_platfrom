"""Pure-Python multi-page PDF 1.4 builder generating rich textbook-quality study material packs."""

import textwrap
from typing import Iterable, Tuple


def _pdf_escape(text: str) -> str:
    ascii_text = (text or "").encode("latin-1", "replace").decode("latin-1")
    return ascii_text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


class _StudyPdfCanvas:
    """Simple multi-page Letter PDF layout engine with headings, wrapped text, tables & code boxes."""

    WIDTH = 612.0
    HEIGHT = 792.0
    MARGIN_X = 46.0
    CONTENT_W = 612.0 - 92.0
    BOTTOM_Y = 58.0

    def __init__(self, doc_title: str, doc_subtitle: str) -> None:
        self.doc_title = doc_title
        self.doc_subtitle = doc_subtitle
        self.pages: list[list[str]] = []
        self.y = 0.0
        self._start_page(first=True)

    def _start_page(self, first: bool = False) -> None:
        cmds: list[str] = [
            "0.985 0.99 1.0 rg",
            f"0 0 {self.WIDTH} {self.HEIGHT} re f",
        ]
        if first:
            cmds.extend(
                [
                    "0.05 0.11 0.24 rg",
                    f"0 {self.HEIGHT - 96} {self.WIDTH} 96 re f",
                    "0.02 0.71 0.83 rg",
                    f"0 {self.HEIGHT - 101} {self.WIDTH} 5 re f",
                    f"BT /F2 20 Tf 1 1 1 rg {self.MARGIN_X} {self.HEIGHT - 44} Td ({_pdf_escape(self.doc_title)}) Tj ET",
                    f"BT /F1 10.5 Tf 0.72 0.91 0.99 rg {self.MARGIN_X} {self.HEIGHT - 70} Td ({_pdf_escape(self.doc_subtitle)}) Tj ET",
                ]
            )
            self.y = self.HEIGHT - 126.0
        else:
            cmds.extend(
                [
                    "0.05 0.11 0.24 rg",
                    f"0 {self.HEIGHT - 42} {self.WIDTH} 42 re f",
                    "0.02 0.71 0.83 rg",
                    f"0 {self.HEIGHT - 44} {self.WIDTH} 2 re f",
                    f"BT /F2 10.5 Tf 1 1 1 rg {self.MARGIN_X} {self.HEIGHT - 27} Td ({_pdf_escape(self.doc_title)}) Tj ET",
                ]
            )
            self.y = self.HEIGHT - 72.0

        self.pages.append(cmds)

    def new_page(self) -> None:
        self._start_page(first=False)

    def _ensure_space(self, needed: float) -> None:
        if self.y - needed < self.BOTTOM_Y:
            self.new_page()

    def _cmd(self, s: str) -> None:
        self.pages[-1].append(s)

    def heading(self, text: str) -> None:
        self._ensure_space(36.0)
        self.y -= 6.0
        self._cmd("0.04 0.45 0.78 rg")
        self._cmd(f"{self.MARGIN_X} {self.y - 2} 4 16 re f")
        self._cmd(
            f"BT /F2 13 Tf 0.06 0.12 0.26 rg {self.MARGIN_X + 12} {self.y + 1} Td ({_pdf_escape(text)}) Tj ET"
        )
        self.y -= 24.0

    def subheading(self, text: str) -> None:
        self._ensure_space(24.0)
        self.y -= 3.0
        self._cmd(
            f"BT /F2 10.8 Tf 0.08 0.32 0.62 rg {self.MARGIN_X} {self.y} Td ({_pdf_escape(text)}) Tj ET"
        )
        self.y -= 17.0

    def paragraph(self, text: str) -> None:
        lines = textwrap.wrap(text, width=88)
        self._ensure_space(len(lines) * 14.5 + 8.0)
        for line in lines:
            self._cmd(
                f"BT /F1 10.2 Tf 0.15 0.20 0.30 rg {self.MARGIN_X} {self.y} Td ({_pdf_escape(line)}) Tj ET"
            )
            self.y -= 14.5
        self.y -= 5.0

    def bullets(self, items: Iterable[str]) -> None:
        for item in items:
            wrapped = textwrap.wrap(item, width=84)
            self._ensure_space(len(wrapped) * 14.0 + 4.0)
            for idx, line in enumerate(wrapped):
                prefix = "- " if idx == 0 else "  "
                self._cmd(
                    f"BT /F1 10 Tf 0.15 0.21 0.31 rg {self.MARGIN_X + 8} {self.y} Td ({_pdf_escape(prefix + line)}) Tj ET"
                )
                self.y -= 14.0
        self.y -= 5.0

    def code_block(self, code_lines: list[str], caption: str | None = None) -> None:
        if caption:
            self._ensure_space(22.0 + len(code_lines) * 13.0)
            self._cmd(
                f"BT /F2 9.5 Tf 0.25 0.30 0.42 rg {self.MARGIN_X} {self.y} Td ({_pdf_escape(caption)}) Tj ET"
            )
            self.y -= 14.0
        else:
            self._ensure_space(16.0 + len(code_lines) * 13.0)

        box_h = len(code_lines) * 13.0 + 14.0
        box_bottom = self.y - box_h + 8.0
        self._cmd("0.07 0.11 0.21 rg")
        self._cmd(f"{self.MARGIN_X} {box_bottom} {self.CONTENT_W} {box_h} re f")
        self._cmd("0.18 0.35 0.65 rg")
        self._cmd(f"{self.MARGIN_X} {box_bottom} 3 {box_h} re f")

        cur_y = self.y - 6.0
        for line in code_lines:
            trimmed = line[:86]
            self._cmd(
                f"BT /F3 9 Tf 0.85 0.94 1.0 rg {self.MARGIN_X + 10} {cur_y} Td ({_pdf_escape(trimmed)}) Tj ET"
            )
            cur_y -= 13.0
        self.y = box_bottom - 12.0

    def table(self, headers: list[str], rows: list[list[str]]) -> None:
        col_count = len(headers)
        col_w = self.CONTENT_W / max(1, col_count)
        row_h = 18.0
        total_h = (len(rows) + 1) * row_h + 8.0
        self._ensure_space(total_h)

        # Header row
        self._cmd("0.09 0.18 0.36 rg")
        self._cmd(f"{self.MARGIN_X} {self.y - 14} {self.CONTENT_W} {row_h} re f")
        for c_idx, h_txt in enumerate(headers):
            x = self.MARGIN_X + c_idx * col_w + 6
            self._cmd(
                f"BT /F2 9 Tf 1 1 1 rg {x} {self.y - 9} Td ({_pdf_escape(h_txt[:28])}) Tj ET"
            )
        self.y -= row_h

        for r_idx, row in enumerate(rows):
            bg = "0.94 0.96 0.99 rg" if r_idx % 2 == 0 else "0.98 0.99 1.0 rg"
            self._cmd(bg)
            self._cmd(f"{self.MARGIN_X} {self.y - 14} {self.CONTENT_W} {row_h} re f")
            for c_idx, cell in enumerate(row):
                x = self.MARGIN_X + c_idx * col_w + 6
                self._cmd(
                    f"BT /F1 8.8 Tf 0.14 0.19 0.28 rg {x} {self.y - 9} Td ({_pdf_escape(str(cell)[:32])}) Tj ET"
                )
            self.y -= row_h
        self.y -= 10.0

    def to_pdf_bytes(self) -> bytes:
        total_pages = len(self.pages)
        # Object 1: Catalog, Object 2: Pages, Objects 3..5: Fonts (Helvetica, Bold, Courier)
        page_obj_ids = []
        content_objs = []
        next_id = 6

        for idx, cmds in enumerate(self.pages, start=1):
            footer = f"SkillVista AI - Complete Course Study Material   |   Page {idx} of {total_pages}"
            cmds.extend(
                [
                    "0.84 0.88 0.94 rg",
                    f"{self.MARGIN_X} 38 {self.CONTENT_W} 0.8 re f",
                    f"BT /F1 8.5 Tf 0.42 0.48 0.58 rg {self.MARGIN_X} 24 Td ({_pdf_escape(footer)}) Tj ET",
                ]
            )
            stream_bytes = "\n".join(cmds).encode("latin-1")
            page_id = next_id
            content_id = next_id + 1
            next_id += 2
            page_obj_ids.append((page_id, content_id))
            content_objs.append((page_id, content_id, stream_bytes))

        kids_str = " ".join(f"{pid} 0 R" for pid, _ in page_obj_ids)
        objs: list[bytes] = [
            b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
            f"2 0 obj << /Type /Pages /Kids [{kids_str}] /Count {total_pages} >> endobj\n".encode("latin-1"),
            b"3 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
            b"4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >> endobj\n",
            b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Courier >> endobj\n",
        ]
        for pid, cid, stream in content_objs:
            objs.append(
                (
                    f"{pid} 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 {int(self.WIDTH)} {int(self.HEIGHT)}] "
                    f"/Resources << /Font << /F1 3 0 R /F2 4 0 R /F3 5 0 R >> >> /Contents {cid} 0 R >> endobj\n"
                ).encode("latin-1")
            )
            objs.append(
                (
                    f"{cid} 0 obj << /Length {len(stream)} >>\nstream\n".encode("latin-1")
                    + stream
                    + b"\nendstream endobj\n"
                )
            )

        out = bytearray(b"%PDF-1.4\n")
        offsets = [0]
        for obj in objs:
            offsets.append(len(out))
            out.extend(obj)
        xref_pos = len(out)
        out.extend(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode("latin-1"))
        for off in offsets[1:]:
            out.extend(f"{off:010d} 00000 n \n".encode("latin-1"))
        out.extend(
            f"trailer << /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("latin-1")
        )
        return bytes(out)


def _build_python_notes() -> Tuple[bytes, int]:
    pdf = _StudyPdfCanvas(
        "Python Programming Complete Study Material",
        "CS101 - Programming | Semester 1 | Academic Year 2026-2027",
    )
    pdf.heading("Module 1: Python Execution Model & Built-in Data Structures")
    pdf.paragraph(
        "Python is an interpreted, dynamically typed, high-level language executed via bytecode compilation "
        "in the CPython Virtual Machine. Every value in Python is an object stored on the heap with a reference "
        "count, type pointer, and underlying data payload."
    )
    pdf.subheading("1.1 Choosing the Right Collection Type")
    pdf.table(
        ["Collection", "Ordered", "Mutable", "Time Complexity (Lookup)", "Primary Use Case"],
        [
            ["list", "Yes", "Yes", "O(1) by index, O(n) scan", "Sequences, stacks, iteration"],
            ["tuple", "Yes", "No", "O(1) by index", "Fixed records, dict keys"],
            ["dict", "Yes (3.7+)", "Yes", "O(1) average hash", "Key-value maps, caches"],
            ["set", "No", "Yes", "O(1) average hash", "Membership, deduplication"],
        ],
    )
    pdf.code_block(
        [
            "# Comprehensions, dictionary merge, and frequency counting",
            "scores = {'alice': 88, 'bob': 74, 'carol': 95}",
            "honors = [name.title() for name, val in scores.items() if val >= 85]",
            "merged = scores | {'dave': 91}",
            "print(honors)  # ['Alice', 'Carol']",
        ],
        caption="Example 1.1: Idiomatic Collections & Comprehensions",
    )

    pdf.new_page()
    pdf.heading("Module 2: Functions, Type Annotations & Decorators")
    pdf.paragraph(
        "Functions in Python are first-class objects: they can be assigned to variables, passed as arguments, "
        "and returned from other functions. Type hints (PEP 484) paired with Pydantic or dataclasses enable "
        "static checking and runtime API validation."
    )
    pdf.subheading("2.1 Arguments, Closures & Decorators")
    pdf.bullets(
        [
            "Positional-only (/), standard positional/keyword, *args, and **kwargs parameters.",
            "Avoid mutable default arguments (use None and initialize inside the function body).",
            "Decorators wrap functions cleanly without modifying their source implementation.",
        ]
    )
    pdf.code_block(
        [
            "from functools import wraps",
            "import time",
            "",
            "def timed(fn):",
            "    @wraps(fn)",
            "    def wrapper(*args, **kwargs):",
            "        start = time.perf_counter()",
            "        result = fn(*args, **kwargs)",
            "        elapsed_ms = (time.perf_counter() - start) * 1000",
            "        print(f'{fn.__name__} completed in {elapsed_ms:.2f} ms')",
            "        return result",
            "    return wrapper",
        ],
        caption="Example 2.1: Timing Decorator Using functools.wraps",
    )

    pdf.new_page()
    pdf.heading("Module 3: Object-Oriented Design, Dataclasses & Context Managers")
    pdf.paragraph(
        "Python supports multiple inheritance with C3 linearization (Method Resolution Order). Modern codebases "
        "favor composition over deep inheritance hierarchies and use dataclasses for structured domain records."
    )
    pdf.code_block(
        [
            "from dataclasses import dataclass, field",
            "from typing import List",
            "",
            "@dataclass",
            "class StudySession:",
            "    topic: str",
            "    minutes: int",
            "    tags: List[str] = field(default_factory=list)",
            "",
            "    def is_deep_work(self) -> bool:",
            "        return self.minutes >= 45",
        ],
        caption="Example 3.1: Clean Domain Modeling with @dataclass",
    )
    pdf.subheading("3.1 Resource Management with Context Managers")
    pdf.paragraph(
        "Context managers guarantee deterministic cleanup of files, locks, and database connections even when "
        "an exception occurs inside the with-block via __enter__ and __exit__."
    )

    pdf.new_page()
    pdf.heading("Module 4: Asynchronous Programming (asyncio) & FastAPI Patterns")
    pdf.paragraph(
        "Asynchronous I/O runs concurrent network and database operations on a single cooperative event loop. "
        "Never block the event loop with synchronous calls like time.sleep() or blocking HTTP clients inside async def."
    )
    pdf.code_block(
        [
            "import asyncio",
            "",
            "async def fetch_skill_score(skill_id: int) -> dict:",
            "    await asyncio.sleep(0.05)  # Simulated async DB I/O",
            "    return {'skill_id': skill_id, 'score': 85}",
            "",
            "async def load_profile() -> list[dict]:",
            "    tasks = [fetch_skill_score(i) for i in (1, 2, 3)]",
            "    return await asyncio.gather(*tasks)  # Runs concurrently",
        ],
        caption="Example 4.1: Concurrent Execution via asyncio.gather()",
    )
    pdf.subheading("4.1 Exception Hierarchy Best Practices")
    pdf.bullets(
        [
            "Catch specific exceptions (ValueError, KeyError, HTTPException) instead of bare except.",
            "Preserve stack traces when re-raising using 'raise CustomError(...) from exc'.",
        ]
    )

    pdf.new_page()
    pdf.heading("Module 5: Worked Exercises & Exam Practice Questions")
    pdf.paragraph(
        "Review the following practice problems and worked solutions before attempting the Python Skill Assessment."
    )
    pdf.subheading("Practice Problem 1: Fixing Shared Mutable Default State")
    pdf.code_block(
        [
            "# Buggy version: items=[] is shared across every call!",
            "def add_tag(tag, items=None):",
            "    if items is None:",
            "        items = []",
            "    items.append(tag)",
            "    return items",
        ]
    )
    pdf.subheading("Quick Self-Check Questions & Answers")
    pdf.bullets(
        [
            "Q1: Why are dictionary lookups O(1) average? Answer: Keys are hashed via __hash__() to array slots.",
            "Q2: What does yield do in a generator? Answer: Pauses execution and emits values lazily with O(1) memory.",
            "Q3: When should you use asyncio vs multiprocessing? Answer: asyncio for I/O-bound concurrency; multiprocessing for CPU-bound work bypassing the GIL.",
            "Q4: What protocol enables 'with open(...) as f:'? Answer: __enter__() and __exit__() context manager methods.",
        ]
    )
    return pdf.to_pdf_bytes(), len(pdf.pages)


def _build_dbms_notes() -> Tuple[bytes, int]:
    pdf = _StudyPdfCanvas(
        "Database Management Systems Study Material",
        "CS204 - Database | Semester 2 | Academic Year 2026-2027",
    )
    pdf.heading("Module 1: Relational Model, Keys & Integrity Constraints")
    pdf.paragraph(
        "A Relational Database Management System (RDBMS) organizes data into relations (tables) consisting of "
        "tuples (rows) and attributes (columns). Data integrity is enforced declaratively at the schema layer."
    )
    pdf.table(
        ["Key / Constraint", "Definition", "SQL Example"],
        [
            ["Primary Key", "Minimal unique non-null row identifier", "id UUID PRIMARY KEY"],
            ["Candidate Key", "Any minimal attribute set uniquely identifying rows", "email VARCHAR UNIQUE NOT NULL"],
            ["Foreign Key", "Referential link to a parent primary key", "REFERENCES users(id) ON DELETE CASCADE"],
            ["Check Constraint", "Boolean domain rule validated per row", "CHECK (score >= 0 AND score <= 100)"],
        ],
    )
    pdf.subheading("1.1 Referential Actions")
    pdf.bullets(
        [
            "ON DELETE CASCADE removes dependent child rows automatically when a parent is deleted.",
            "ON DELETE RESTRICT prevents deleting a parent row if dependent children still exist.",
            "ON DELETE SET NULL clears the foreign key column while retaining the child audit record.",
        ]
    )

    pdf.new_page()
    pdf.heading("Module 2: Functional Dependencies & Normalization (1NF to BCNF)")
    pdf.paragraph(
        "Normalization eliminates insertion, update, and deletion anomalies caused by redundant data storage "
        "by decomposing tables along functional dependencies (X -> Y)."
    )
    pdf.table(
        ["Normal Form", "Requirement", "Eliminated Anomaly"],
        [
            ["1NF", "Atomic values, no repeating groups", "Multi-valued columns / nested arrays"],
            ["2NF", "1NF + no partial dependency on composite PK", "Attributes depending on half a key"],
            ["3NF", "2NF + no transitive dependencies (A->B->C)", "Non-key attributes predicting non-keys"],
            ["BCNF", "Every determinant X in X->Y is a superkey", "Overlapping candidate key anomalies"],
        ],
    )
    pdf.subheading("2.1 Worked BCNF Decomposition Example")
    pdf.paragraph(
        "Given Enrollment(student_id, course_id, instructor, room) where (student_id, course_id) -> instructor "
        "and instructor -> room: room transitively depends on instructor. Decompose into CourseInstructors(course_id, instructor), "
        "InstructorRooms(instructor, room), and Enrollments(student_id, course_id)."
    )

    pdf.new_page()
    pdf.heading("Module 3: SQL Joins, Window Functions & Common Table Expressions")
    pdf.paragraph(
        "Analytical queries frequently aggregate metrics per group without collapsing rows. PostgreSQL window "
        "functions compute rankings, running totals, and percentiles cleanly over OVER(PARTITION BY ... ORDER BY ...)."
    )
    pdf.code_block(
        [
            "WITH student_avg AS (",
            "  SELECT s.id, s.full_name, AVG(a.score_percent) AS avg_score",
            "  FROM student_profiles s",
            "  JOIN assessment_attempts a ON a.student_id = s.id",
            "  GROUP BY s.id, s.full_name",
            ")",
            "SELECT full_name, ROUND(avg_score, 1) AS avg_score,",
            "       RANK() OVER (ORDER BY avg_score DESC) AS leaderboard_rank",
            "FROM student_avg;",
        ],
        caption="Example 3.1: CTE + Window Ranking Query in PostgreSQL",
    )

    pdf.new_page()
    pdf.heading("Module 4: Indexing Internals & Query Optimization")
    pdf.paragraph(
        "B-Tree indexes maintain balanced sorted pointers enabling O(log N) range and equality lookups. "
        "Composite index column order follows the Leftmost Prefix Rule: an index on (student_id, due_at) "
        "accelerates WHERE student_id = ? AND due_at < ?, as well as WHERE student_id = ? alone."
    )
    pdf.code_block(
        [
            "-- Composite index for Accountability overdue lookups",
            "CREATE INDEX ix_learning_activities_student_due",
            "ON learning_activities (student_id, due_at);",
            "",
            "EXPLAIN ANALYZE",
            "SELECT id, title FROM learning_activities",
            "WHERE student_id = '550e8400-e29b-41d4-a716-446655440000'",
            "  AND due_at < NOW();",
        ],
        caption="Example 4.1: Composite Index Verification with EXPLAIN ANALYZE",
    )

    pdf.new_page()
    pdf.heading("Module 5: ACID Transactions, MVCC Isolation & Exam Review")
    pdf.bullets(
        [
            "Atomicity: All operations succeed together or roll back cleanly via WAL (Write-Ahead Log).",
            "Consistency: Every transaction transitions the database between valid constraint-checked states.",
            "Isolation: PostgreSQL MVCC lets readers never block writers; default READ COMMITTED avoids dirty reads.",
            "Durability: Committed changes survive crashes once flushed to the WAL on disk.",
        ]
    )
    pdf.subheading("Practice Questions & Solutions")
    pdf.bullets(
        [
            "Q1: Why does WHERE UPPER(email) = 'X' skip a normal B-Tree index on email? Answer: Functions prevent direct tree traversal unless an expression index on UPPER(email) is created.",
            "Q2: Difference between WHERE and HAVING? Answer: WHERE filters rows before grouping; HAVING filters aggregated groups after GROUP BY.",
            "Q3: When do you choose GIN over B-Tree in PostgreSQL? Answer: For JSONB containment, array lookups, and full-text search tokens.",
        ]
    )
    return pdf.to_pdf_bytes(), len(pdf.pages)


def _build_networks_notes() -> Tuple[bytes, int]:
    pdf = _StudyPdfCanvas(
        "Computer Networks Complete Study Material",
        "CS208 - Networks | Semester 2 | Academic Year 2026-2027",
    )
    pdf.heading("Module 1: Layered Architecture (OSI vs TCP/IP) & Encapsulation")
    pdf.paragraph(
        "Modern internet communication separates responsibilities into stacked protocol layers. As application data "
        "travels down the sender stack, each layer prepends its own header (encapsulation): Data -> Segment -> Packet -> Frame -> Bits."
    )
    pdf.table(
        ["TCP/IP Layer", "OSI Equivalent(s)", "PDU Name", "Core Protocols"],
        [
            ["Application", "Layers 5, 6, 7", "Message / Data", "HTTP/2, HTTPS, DNS, SMTP, SSH"],
            ["Transport", "Layer 4", "Segment / Datagram", "TCP, UDP, QUIC"],
            ["Internet", "Layer 3", "Packet / Datagram", "IPv4, IPv6, ICMP, OSPF, BGP"],
            ["Link / Physical", "Layers 1, 2", "Frame / Bits", "Ethernet (802.3), Wi-Fi, ARP"],
        ],
    )

    pdf.new_page()
    pdf.heading("Module 2: IPv4 Subnetting, CIDR & Internet Routing")
    pdf.paragraph(
        "Classless Inter-Domain Routing (CIDR) writes an IPv4 network prefix as A.B.C.D/N where N bits identify "
        "the network and (32 - N) bits identify hosts. Usable host addresses equal 2^(32-N) - 2 (reserving network ID and broadcast)."
    )
    pdf.code_block(
        [
            "Worked Subnetting Example: 192.168.10.0/26",
            "Prefix bits  = 26  => Host bits = 32 - 26 = 6",
            "Subnet mask  = 255.255.255.192",
            "Block size   = 2^6 = 64 addresses per subnet",
            "Usable hosts = 64 - 2 = 62 hosts (.1 to .62)",
            "Broadcast    = 192.168.10.63",
        ],
        caption="Example 2.1: Step-by-Step CIDR Subnet Calculation",
    )
    pdf.bullets(
        [
            "Intra-AS Routing (IGP): OSPF uses Dijkstra link-state shortest path; RIP uses distance vector.",
            "Inter-AS Routing (EGP): BGP connects autonomous systems globally based on AS-path & policy.",
        ]
    )

    pdf.new_page()
    pdf.heading("Module 3: Transport Layer - TCP Reliability vs UDP Speed")
    pdf.paragraph(
        "TCP establishes connection state via the 3-way handshake (SYN -> SYN-ACK -> ACK), tracks sequence/acknowledgment "
        "numbers, and adapts sending rates using Congestion Control (Slow Start + AIMD) and Flow Control (rwnd)."
    )
    pdf.table(
        ["Feature", "TCP", "UDP"],
        [
            ["Connection Setup", "Connection-oriented (3-way handshake)", "Connectionless (0-RTT)"],
            ["Reliability", "Retransmission, checksum, ordering", "Best-effort, checksum only"],
            ["Header Overhead", "20 to 60 bytes", "8 bytes fixed"],
            ["Ideal Workloads", "REST APIs, file transfer, SSH, DB", "DNS, WebRTC, VoIP, gaming"],
        ],
    )

    pdf.new_page()
    pdf.heading("Module 4: DNS Resolution, HTTP/2, REST & WebSockets")
    pdf.paragraph(
        "When a browser requests https://skillvista.ai, the local DNS stub resolver queries the recursive resolver, "
        "which traverses Root -> TLD (.ai) -> Authoritative nameservers to resolve the IP address before TCP/TLS begins."
    )
    pdf.code_block(
        [
            "HTTP/1.1 Request/Response Anatomy:",
            "GET /api/v1/study-materials HTTP/1.1",
            "Host: localhost:8000",
            "Authorization: Bearer <jwt_access_token>",
            "Accept: application/pdf",
            "",
            "HTTP/1.1 200 OK | 201 Created | 401 Unauthorized | 403 Forbidden | 404 Not Found",
        ],
        caption="Example 4.1: Authenticated HTTP API Exchange",
    )
    pdf.bullets(
        [
            "HTTP/2 introduces binary framing and stream multiplexing over a single TCP connection, eliminating HTTP head-of-line blocking.",
            "WebSockets upgrade an HTTP connection (101 Switching Protocols) into full-duplex persistent framing.",
        ]
    )

    pdf.new_page()
    pdf.heading("Module 5: Network Security (TLS 1.3, Certificates & CORS) & Practice Q&A")
    pdf.paragraph(
        "TLS 1.3 encrypts traffic with forward-secret Ephemeral Diffie-Hellman (ECDHE) keys in just 1-RTT, "
        "verifying server identity via X.509 certificate chains signed by trusted Certificate Authorities."
    )
    pdf.bullets(
        [
            "Q1: Why does TLS 1.3 improve both speed and security over TLS 1.2? Answer: Cuts handshake to 1-RTT and removes weak RSA static key exchange and CBC ciphers.",
            "Q2: What problem does ARP solve? Answer: Maps known Layer 3 IPv4 addresses to Layer 2 MAC hardware addresses on a LAN.",
            "Q3: Why do browsers send OPTIONS preflight requests? Answer: CORS checks whether cross-origin requests with Authorization headers are permitted by the server.",
        ]
    )
    return pdf.to_pdf_bytes(), len(pdf.pages)


def _build_ml_notes() -> Tuple[bytes, int]:
    pdf = _StudyPdfCanvas(
        "Machine Learning Complete Study Material",
        "CS302 - AI & ML | Semester 2 | Academic Year 2026-2027",
    )
    pdf.heading("Module 1: ML Taxonomy, Feature Engineering & Leakage Prevention")
    pdf.paragraph(
        "Machine Learning constructs mathematical models that generalize patterns from observed training examples "
        "to unseen test inputs. Strict separation between training, validation, and held-out test sets prevents "
        "optimistic data leakage."
    )
    pdf.table(
        ["Paradigm", "Input / Signal", "Representative Tasks & Algorithms"],
        [
            ["Supervised", "Labeled pairs (X, y)", "Regression, classification (XGBoost, Logistic, MLP)"],
            ["Unsupervised", "Unlabeled features X", "Clustering (K-Means, DBSCAN), PCA reduction"],
            ["Reinforcement", "State, action, reward", "Control policies, Q-learning, PPO"],
        ],
    )
    pdf.subheading("1.1 Critical Rule Against Data Leakage")
    pdf.paragraph(
        "Always fit scalers (StandardScaler), imputers, and TF-IDF vectorizers ONLY on X_train, then call "
        ".transform() on X_val and X_test using a Scikit-Learn Pipeline."
    )

    pdf.new_page()
    pdf.heading("Module 2: Regression, Gradient Descent & Regularization")
    pdf.paragraph(
        "Linear regression fits y_hat = w^T x + b by minimizing Mean Squared Error (MSE). Gradient descent updates "
        "parameters iteratively opposite the loss gradient: w <- w - eta * grad_w(L)."
    )
    pdf.bullets(
        [
            "Ridge (L2 Regularization): Adds lambda * sum(w_i^2); shrinks correlated weights smoothly.",
            "Lasso (L1 Regularization): Adds lambda * sum(|w_i|); produces sparse models by zeroing weak features.",
            "RMSE reports error in target units; R^2 measures fraction of variance explained (max 1.0).",
        ]
    )
    pdf.code_block(
        [
            "from sklearn.pipeline import Pipeline",
            "from sklearn.preprocessing import StandardScaler",
            "from sklearn.linear_model import Ridge",
            "",
            "reg_pipe = Pipeline([",
            "    ('scaler', StandardScaler()),",
            "    ('model', Ridge(alpha=1.0)),",
            "])",
            "reg_pipe.fit(X_train, y_train)",
        ],
        caption="Example 2.1: Leak-Free Regularized Regression Pipeline",
    )

    pdf.new_page()
    pdf.heading("Module 3: Classification Algorithms & Ensemble Methods")
    pdf.paragraph(
        "Logistic regression transforms a linear score via the sigmoid function sigma(z) = 1 / (1 + e^-z) "
        "minimizing Binary Cross-Entropy (Log Loss). Tree ensembles combine weak decision trees to capture "
        "nonlinear feature interactions accurately."
    )
    pdf.table(
        ["Algorithm", "How It Combines Predictions", "Strengths"],
        [
            ["Decision Tree", "Recursive Gini/Entropy splits", "Interpretable, non-linear"],
            ["Random Forest", "Bagging trees + random feature subsets", "Low variance, robust baseline"],
            ["Gradient Boosting", "Sequential trees fitting prior residuals", "Top tabular accuracy (XGBoost)"],
            ["SVM (RBF Kernel)", "Maximum margin separating hyperplane", "Strong in medium high-dim spaces"],
        ],
    )

    pdf.new_page()
    pdf.heading("Module 4: Bias-Variance Tradeoff & Evaluation Metrics")
    pdf.paragraph(
        "High bias (underfitting) yields poor accuracy on both train and test sets. High variance (overfitting) "
        "yields near-100% train accuracy but degrades sharply on validation data. Use Stratified K-Fold CV to tune hyperparameters."
    )
    pdf.code_block(
        [
            "Confusion Matrix Definitions (Binary):",
            "  Precision = TP / (TP + FP)   -> Avoid false alarms",
            "  Recall    = TP / (TP + FN)   -> Catch true positives (medical/fraud)",
            "  F1-Score  = 2 * (Prec * Rec) / (Prec + Rec)",
            "  ROC-AUC   = Threshold-independent ranking quality across TPR vs FPR",
        ],
        caption="Module 4 Reference: Choosing Metrics Beyond Raw Accuracy",
    )

    pdf.new_page()
    pdf.heading("Module 5: Unsupervised Learning (K-Means, PCA) & Exam Practice")
    pdf.paragraph(
        "PCA projects correlated features onto orthogonal eigenvectors of the covariance matrix ordered by maximum "
        "explained variance. K-Means partitions points into K clusters minimizing Within-Cluster Sum of Squares (inertia)."
    )
    pdf.bullets(
        [
            "Q1: Why is Accuracy misleading on a 99% negative / 1% positive fraud dataset? Answer: Predicting all negatives gives 99% accuracy with 0% recall; use PR-AUC / F1.",
            "Q2: What does increasing Ridge alpha do? Answer: Increases regularization penalty, reducing variance and weights toward zero.",
            "Q3: Why normalize features before KNN, SVM, and PCA? Answer: Distance and variance calculations are dominated by large-scale features if unscaled.",
        ]
    )
    return pdf.to_pdf_bytes(), len(pdf.pages)


def build_seeded_study_pdf(title: str) -> Tuple[bytes, int]:
    """Return multi-page (pdf_bytes, page_count) for a seeded starter study material title."""
    key = (title or "").strip().lower()
    if "python" in key:
        return _build_python_notes()
    if "database" in key or "dbms" in key:
        return _build_dbms_notes()
    if "network" in key:
        return _build_networks_notes()
    return _build_ml_notes()
