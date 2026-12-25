# KẾ HOẠCH TRIỂN KHAI 2 TUẦN: Graph Algorithm Visualizer (Desktop App)

> **Thời gian dự kiến:** 14 ngày (2 tuần)  
> **Công nghệ:** Python 3.10+, PySide6 (Qt6), Pure Python Algorithms, `pytest`  
> **Nguyên tắc kiến trúc:** Separation of Concerns (`core/` và `algorithms/` tuyệt đối không import `PySide6` hay `networkx`; không dùng `time.sleep()`, mô phỏng hoàn toàn bằng cơ chế Snapshot `AlgorithmStep`).

---

## 1. Tổng quan Lộ trình 2 Tuần

| Tuần | Phase | Mục tiêu chính (Milestone) | Thời gian |
| :--- | :--- | :--- | :--- |
| **Tuần 1** | **Phase 1** | Core Data Models (`Graph`, `AlgorithmStep`) & `GraphCanvas` tương tác hoàn chỉnh (MVP 1) | Ngày 1 – Ngày 4 |
| **Tuần 1** | **Phase 2** | File I/O (`.txt`, `.json`), Graph Generator (5 loại) & Auto-Layout (Circular, Force-Directed) | Ngày 5 – Ngày 7 |
| **Tuần 2** | **Phase 3** | `PlaybackBar` (`QTimer`), 4 `QDockWidget` Inspector đồng bộ Signal/Slot, thuật toán BFS & DFS | Ngày 8 – Ngày 10 |
| **Tuần 2** | **Phase 4** | Dijkstra, Bellman-Ford, Prim, Kruskal (DSU), `styles.qss` (Dark/Light Mode), Test toàn diện & Đóng gói | Ngày 11 – Ngày 14 |

---

## 2. Bản đồ Skills hỗ trợ dự án (`.agents/skills/`)

Các skill chuyên biệt đã được cấu hình sẵn trong workspace cùng bộ quy tắc kiến trúc tại `AGENTS.md`:

| Skill | Đường dẫn | Áp dụng cho Phase | Mục đích |
| :--- | :--- | :--- | :--- |
| `pyside6-graph-canvas` | `.agents/skills/pyside6-graph-canvas/SKILL.md` | Phase 1, 3, 4 | Quy chuẩn `QGraphicsView`/`QGraphicsScene`, 3 chế độ chuột, đường cong Bézier 2 chiều, Zoom/Pan, 4 Docks, `PlaybackBar`, QSS. |
| `graph-io-and-layout` | `.agents/skills/graph-io-and-layout/SKILL.md` | Phase 2 | Chuẩn định dạng `.txt`/`.json`, 5 bộ sinh đồ thị có `seed`, thuật toán Circular & Fruchterman–Reingold. |
| `graph-algorithm-authoring` | `.agents/skills/graph-algorithm-authoring/SKILL.md` | Phase 3, 4 | Chuẩn `BaseAlgorithm`, ghi snapshot bất biến (`AlgorithmStep`), kiểm tra đầu vào, giải thích tiếng Việt và test edge cases. |
| `phase-verification` | `.agents/skills/phase-verification/SKILL.md` | Cuối mỗi Phase | Runbook kiểm duyệt biên kiến trúc (không import Qt/networkx trong core), chạy `pytest` và smoke test UI. |

---

## 3. Kế hoạch chi tiết theo từng ngày

### TUẦN 1: Nền tảng Core, Canvas soạn thảo, I/O, Generator & Layout

#### Phase 1: Core Data & Graph Canvas (Ngày 1 – Ngày 4)

- **Ngày 1 — Khởi tạo dự án & Core Data Models**
  - Thiết lập môi trường Python (`venv`), tạo `requirements.txt` (`PySide6`, `pytest`) và cấu trúc thư mục theo đặc tả (`core/`, `algorithms/`, `ui/panels/`, `tests/`).
  - Cài đặt `core/graph.py`: `Node(id, label, x, y)`, `Edge(u, v, weight)`, `Graph` hỗ trợ `directed`/`undirected`, `weighted`/`unweighted`, thêm/xóa/sửa đỉnh & cạnh, danh sách kề, kiểm tra cạnh ngược chiều.
  - Cài đặt `core/step.py`: dataclass `AlgorithmStep` đầy đủ các trường (`step_index`, `description`, `code_line`, `node_states`, `edge_states`, `structure_name`, `structure_data`, `table_data`).
  - Viết unit test nền tảng trong `tests/test_graph.py`.

- **Ngày 2 — Graphics Items (`NodeItem`, `EdgeItem`) & Khung `MainWindow`**
  - Cài đặt `ui/graph_items.py`:
    - `NodeItem(QGraphicsEllipseItem)`: hiển thị nhãn đỉnh, đổi màu theo trạng thái (`unvisited`, `visiting`, `visited`, `start`, `target`, `path`), tự cập nhật cạnh khi di chuyển (`ItemPositionHasChanged`).
    - `EdgeItem(QGraphicsPathItem)`: cắt điểm đầu/cuối đúng viền hình tròn đỉnh, vẽ mũi tên cho đồ thị có hướng, vẽ đường cong Bézier (`quadTo`) tự động tách nhau khi có cặp cạnh ngược chiều `(u -> v)` và `(v -> u)`, hiển thị nhãn trọng số không bị chồng lấp.
  - Tạo `ui/main_window.py` và `main.py` khởi chạy `QApplication` với Canvas ở vùng trung tâm.

- **Ngày 3 — Tương tác soạn thảo đồ thị (`GraphCanvas`)**
  - Cài đặt `ui/graph_canvas.py` với 3 chế độ thao tác + phím tắt:
    1. `Select / Move` (`1`): kéo thả đỉnh đồng bộ tọa độ về `core.graph.Node`.
    2. `Add Node` (`2`): click vùng trống tạo đỉnh mới.
    3. `Add Edge` (`3`): kéo từ đỉnh `u` sang `v` kèm đường nét đứt bám chuột (`preview_line`).
  - Cài đặt Context Menu (chuột phải vào đỉnh/cạnh): Xóa, Sửa nhãn đỉnh / trọng số cạnh, Đặt làm đỉnh `Start`, Đặt làm đỉnh `Target`.

- **Ngày 4 — Điều hướng Canvas, Toolbar & Nghiệm thu Phase 1 (MVP 1)**
  - Cài đặt Zoom In/Out bằng cuộn chuột (`AnchorUnderMouse`, giới hạn tỉ lệ `0.2x`–`3.0x`) và Pan bằng chuột giữa hoặc `Space + kéo`.
  - Hoàn thiện Toolbar cơ bản: chuyển đổi chế độ (`1`/`2`/`3`), toggle `Có hướng / Vô hướng`, `Có trọng số / Không trọng số`, nút `Clear Graph`, và bảng chú thích màu sắc (Legend).
  - **Cổng kiểm duyệt Phase 1:** Chạy `phase-verification` (`pytest`, kiểm tra không import Qt trong `core/`, test tay toàn bộ thao tác vẽ & chỉnh sửa trên `python main.py`).

#### Phase 2: Input/Output, Generator & Auto-Layout (Ngày 5 – Ngày 7)

- **Ngày 5 — Auto-Layout & Graph Generator**
  - Cài đặt `core/layout.py`:
    - `circular_layout(graph, center, radius)`
    - `force_directed_layout(graph, width, height, iterations, seed)` theo thuật toán Fruchterman–Reingold (có giới hạn khung nhìn và tránh chia cho 0).
  - Cài đặt `core/generator.py`: hỗ trợ 5 loại cấu trúc (`Random`, `Tree`, `DAG`, `Grid`, `Complete`) có tham số `n`, `directed`, `weighted`, khoảng trọng số `[min_w, max_w]` và `seed` để kiểm thử tái lập.

- **Ngày 6 — File I/O (`.txt` & `.json`)**
  - Cài đặt `core/file_io.py`:
    - Đọc/ghi `.txt` (Edge List: dòng 1 `n m directed weighted`, `m` dòng tiếp theo `u v [w]`; tự động gọi `layout.py` khi đọc `.txt`).
    - Đọc/ghi `.json` lưu toàn bộ metadata + tọa độ `(x, y)` từng đỉnh.
    - Xử lý ngoại lệ và thông báo lỗi tiếng Việt rõ ràng khi file sai định dạng.
  - Bổ sung unit test cho `file_io`, `generator`, `layout` trong `tests/test_graph.py`.

- **Ngày 7 — Tích hợp UI Phase 2 & Nghiệm thu Tuần 1**
  - Tích hợp lên Menu `File` (`Mở file...`, `Lưu file...`, hỗ trợ cả `.json` và `.txt`), dialog `Sinh đồ thị ngẫu nhiên` (chọn loại, số đỉnh, trọng số) và nút `Auto-Layout` (`Circular` / `Force-Directed`) trên Toolbar.
  - **Cổng kiểm duyệt Phase 2:** Chạy `phase-verification`, kiểm thử round-trip `.json`, đọc `.txt` tự dàn trang, sinh đủ 5 dạng đồ thị, rà soát và sửa lỗi tồn đọng cuối Tuần 1.

---

### TUẦN 2: Playback Engine, Multi-panel Docks, 6 Thuật toán & Hoàn thiện

#### Phase 3: Playback Engine, Multi-panel Docks & BFS/DFS (Ngày 8 – Ngày 10)

- **Ngày 8 — Bộ điều khiển chạy từng bước (`PlaybackBar`) & Khóa chỉnh sửa**
  - Cài đặt `ui/playback_bar.py`:
    - Các nút: `|<` (Về đầu), `<` (Lùi 1 bước), `Play / Pause` (dùng `QTimer`), `>` (Tiến 1 bước), `>|` (Về cuối).
    - Thanh trượt tiến độ (`QSlider`) + nhãn `Step X / Total`.
    - Chọn tốc độ (`0.25x`, `0.5x`, `1x`, `2x`, `4x`).
  - Cài đặt cơ chế đồng bộ `Signal/Slot` (`step_changed(int)`) lên `MainWindow`.
  - Áp dụng ràng buộc: khóa chỉnh sửa đồ thị khi đang ở chế độ mô phỏng; tự động reset trạng thái mô phỏng khi quay lại chế độ soạn thảo.

- **Ngày 9 — Hệ thống 4 cửa sổ đa năng (`QDockWidget`)**
  - Cài đặt 4 panel trong `ui/panels/`:
    - `pseudocode_panel.py`: hiển thị mã giả thuật toán đang chọn, highlight dòng `code_line`.
    - `state_panel.py`: trực quan hóa `Queue`, `Stack`, `Min-Heap`, `DSU` dạng thẻ/khối trực quan.
    - `table_panel.py`: bảng `dist[]`, `parent[]`, `visited[]`; so sánh với bước `i - 1` để tô nổi bật ô vừa thay đổi.
    - `log_panel.py`: hiển thị câu giải thích tiếng Việt của bước hiện tại và danh sách lịch sử các bước đã qua.
  - Gắn 4 `QDockWidget` vào `MainWindow`, hỗ trợ kéo thả tự do và bật/tắt từng Dock trong menu `View`.

- **Ngày 10 — `BaseAlgorithm`, BFS, DFS & Nghiệm thu Phase 3**
  - Cài đặt `algorithms/base.py` (`BaseAlgorithm` với `name`, `pseudocode`, `validate()`, `run()`).
  - Cài đặt `algorithms/bfs.py` (Queue) và `algorithms/dfs.py` (Stack / đệ quy tường minh bằng Stack để trực quan hóa rõ cấu trúc dữ liệu), ghi đầy đủ snapshot bất biến và giải thích tiếng Việt.
  - Tích hợp chọn thuật toán & nút `Chạy thuật toán` lên Toolbar.
  - Viết unit test BFS/DFS trong `tests/test_algorithms.py`.
  - **Cổng kiểm duyệt Phase 3:** Chạy `phase-verification`, kiểm thử chạy từng bước, tua ngược (`<`, kéo slider về trước), đổi tốc độ, kiểm tra đồng bộ cả 4 Docks và Canvas.

#### Phase 4: Thuật toán nâng cao, UI Polish & Đóng gói (Ngày 11 – Ngày 14)

- **Ngày 11 — Thuật toán đường đi ngắn nhất: Dijkstra & Bellman-Ford**
  - Cài đặt `algorithms/dijkstra.py`: dùng `heapq` (Min-Heap), kiểm tra đầu vào và cảnh báo tiếng Việt nếu đồ thị có trọng số âm, tô sáng đường đi ngắn nhất (`path`) nếu có `target_node`.
  - Cài đặt `algorithms/bellman_ford.py`: hỗ trợ cạnh trọng số âm, ghi nhận từng vòng relax (`V - 1` lượt), phát hiện và cảnh báo **chu trình âm (Negative Cycle)** ở lượt thứ `V`.
  - Kiểm thử trực quan trên `StatePanel`, `TablePanel` và `LogPanel`.

- **Ngày 12 — Cây khung nhỏ nhất (MST): Prim & Kruskal (DSU)**
  - Cài đặt `algorithms/prim.py`: dùng Min-Heap, kiểm tra điều kiện đồ thị vô hướng, đánh dấu cạnh thuộc MST (`mst`) và cạnh bị loại (`rejected`).
  - Cài đặt `algorithms/kruskal.py`: tự cài đặt Disjoint Set Union (`find` có path compression, `union` theo rank), hiển thị trực quan các tập hợp DSU trên `StatePanel`, đánh dấu cạnh chấp nhận (`mst`) hoặc tạo chu trình (`rejected`).

- **Ngày 13 — Giao diện hiện đại (`styles.qss`) & Kiểm thử UX toàn diện**
  - Hoàn thiện `ui/styles.qss`: giao diện **Dark Mode** hiện đại, độ tương phản cao, font chữ rõ ràng phù hợp trình chiếu/thuyết trình; hỗ trợ chuyển đổi nhanh Dark/Light Mode trong menu `View`.
  - Tinh chỉnh bảng màu trạng thái đỉnh/cạnh đồng bộ với Legend.
  - Kiểm thử thủ công toàn bộ kịch bản khó: đồ thị rỗng, đồ thị 1 đỉnh, đồ thị không liên thông, đồ thị có cạnh 2 chiều ngược nhau, trọng số âm, chu trình âm, đổi loại đồ thị giữa chừng.

- **Ngày 14 — Hoàn thiện Unit Tests, Rà soát cuối & Bàn giao**
  - Hoàn thiện đầy đủ `tests/test_algorithms.py` cho cả 6 thuật toán (bao gồm kiểm tra tính bất biến của snapshot và phạm vi `code_line`).
  - Chạy toàn bộ `phase-verification`: đảm bảo 0 lỗi `pytest`, 0 vi phạm Separation of Concerns, `python main.py` khởi chạy mượt mà.
  - Viết `README.md` (hướng dẫn cài đặt, chạy ứng dụng, định dạng file `.txt`/`.json`, phím tắt và tạo sẵn thư mục `samples/` chứa vài đồ thị mẫu để demo).

---

## 4. Tiêu chí nghiệm thu theo từng Phase (Definition of Done)

- **Phase 1 (MVP 1):** Vẽ/kéo/xóa đỉnh & cạnh mượt mà; cạnh 2 chiều vẽ cong Bézier không đè nhau; Zoom/Pan hoạt động chuẩn; `core/` không import `PySide6`; `pytest tests/test_graph.py` pass.
- **Phase 2:** Đọc/ghi `.json` giữ nguyên tọa độ; đọc `.txt` tự chạy layout hợp lý; sinh được đủ 5 loại đồ thị; Auto-Layout (Circular & Force-Directed) không để đỉnh trùng tọa độ.
- **Phase 3:** BFS & DFS chạy từng bước, tua tới/lui/kéo slider tức thời mà không sai trạng thái; cả 4 Dock Panels đồng bộ chính xác với Canvas; đồ thị được khóa chỉnh sửa khi đang mô phỏng.
- **Phase 4:** Đủ 6 thuật toán hoạt động chính xác với mọi cảnh báo đầu vào (trọng số âm ở Dijkstra, chu trình âm ở Bellman-Ford, đồ thị có hướng ở Prim/Kruskal); Dark Mode đẹp & rõ ràng; 100% unit tests pass.

---

## 5. Rủi ro kỹ thuật & Biện pháp phòng tránh

| Rủi ro | Ảnh hưởng | Biện pháp phòng tránh |
| :--- | :--- | :--- |
| Quên copy dict/list khi lưu `AlgorithmStep` | Tua ngược (`Prev` / Slider) hiển thị sai trạng thái | Bắt buộc sao chép sâu (`copy.deepcopy` hoặc dict comprehension mới) ở mỗi bước + viết unit test kiểm tra `steps[i].node_states is not steps[i+1].node_states`. |
| Cạnh 2 chiều `(u -> v)` và `(v -> u)` bị đè nhau | Khó đọc hướng mũi tên và trọng số | Kiểm tra cạnh đối xứng trong `EdgeItem.update_position()` và uốn cong bằng `QPainterPath.quadTo()` lệch pháp tuyến. |
| Xung đột chuột giữa Pan, kéo đỉnh và nối cạnh | Trải nghiệm vẽ khó chịu | Tách rõ state machine 3 chế độ (`SELECT`, `ADD_NODE`, `ADD_EDGE`) và ưu tiên Pan khi giữ chuột giữa hoặc phím `Space`. |
| Đồ thị lớn làm chậm Force-Directed Layout | UI bị khựng khi bấm Auto-Layout | Giới hạn số vòng lặp hợp lý (100–150 iterations), tối ưu khoảng cách bình phương, tránh gọi vẽ lại trong từng iteration (chỉ cập nhật scene 1 lần sau khi tính xong). |
