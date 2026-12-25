# Graph Algorithm Visualizer (Desktop App — Python + PySide6)

Ứng dụng Desktop chạy local bằng **Python 3.10+** và **PySide6 (Qt6)** giúp soạn thảo đồ thị trực quan và mô phỏng **từng bước (step-by-step)** 6 thuật toán đồ thị kinh điển.

## Tính năng nổi bật
- **Soạn thảo đồ thị trực quan (`GraphCanvas`):**
  - 3 chế độ + phím tắt: **Chọn/Di chuyển (`1`)**, **Thêm đỉnh (`2`)**, **Nối cạnh (`3`)**.
  - Tự động uốn cong Bézier cho cặp cạnh ngược chiều `(u -> v)` và `(v -> u)`, đồng thời cho phép **kéo trực tiếp cạnh để uốn cong tự do**.
  - Chuột phải / double-click để sửa nhãn đỉnh, trọng số cạnh (hỗ trợ số thực & số âm), đặt **Start (`S`) / Target (`T`)**, đặt lại độ cong hoặc xóa.
  - Zoom theo vị trí con trỏ, Pan bằng chuột giữa hoặc `Space + kéo`, chuyển đổi Có hướng/Vô hướng & Có trọng số/Không trọng số.
- **Đầu vào linh hoạt & Auto-Layout:**
  - Sinh đồ thị ngẫu nhiên theo 5 cấu trúc: **Random**, **Tree**, **DAG**, **Grid**, **Complete ($K_n$)**.
  - Tự động dàn trang: **Circular** & **Force-Directed (Fruchterman–Reingold)**.
  - Lưu / Mở file **`.json`** (bảo toàn tọa độ & độ cong cạnh) và **`.txt`** (Edge List, tự chạy Auto-Layout khi mở).
- **6 Thuật toán thuần Python (không phụ thuộc `networkx`) & Snapshot Playback:**
  - **BFS** (`Queue`), **DFS** (`Stack`), **Dijkstra** (`Min-Heap`, cảnh báo trọng số âm), **Bellman-Ford** (hỗ trợ trọng số âm & phát hiện chu trình âm), **Prim** (`Min-Heap`), **Kruskal** (`DSU`).
  - Thanh điều khiển `|<`, `<`, `▶ Phát / ⏸ Tạm dừng` (`QTimer`), `>`, `>|`, thanh trượt tua tiến độ và tốc độ `0.25x` – `4x`.
- **4 cửa sổ Inspector đa năng (`QDockWidget`) & Dark/Light Mode:**
  - **Mã giả** (tô sáng dòng đang chạy), **Cấu trúc dữ liệu**, **Bảng trạng thái** (tô vàng ô vừa cập nhật), **Nhật ký giải thích tiếng Việt** (click lịch sử để tua về bước cũ).
  - Chuyển đổi **Dark Mode / Light Mode** trong menu `Hiển thị (View)`.

## Cài đặt & Chạy ứng dụng

```powershell
# 1. Tạo môi trường ảo (nếu chưa có)
python -m venv .venv

# 2. Cài đặt thư viện
.\.venv\Scripts\pip.exe install -r requirements.txt

# 3. Khởi chạy ứng dụng
.\.venv\Scripts\python.exe main.py
```

## Chạy kiểm thử (`pytest`)

```powershell
.\.venv\Scripts\pytest.exe -v
```

## Đồ thị mẫu để demo (`samples/`)
- `samples/sample_dijkstra.json`: Đồ thị có hướng trọng số dương (demo **BFS, DFS, Dijkstra**).
- `samples/sample_negative_weights.txt`: Đồ thị có trọng số âm (demo cảnh báo ở **Dijkstra** và chạy chính xác ở **Bellman-Ford**).
- `samples/sample_mst.json`: Đồ thị vô hướng có trọng số (demo **Prim** và **Kruskal + DSU**).
