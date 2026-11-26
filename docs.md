# Gantrack

**Gantrack** là ứng dụng desktop gọn nhẹ viết bằng Python thuần giúp trực quan hóa tiến độ dự án dưới dạng biểu đồ Gantt, hỗ trợ quản lý phụ thuộc (`Blocked by` / `Blocking`), phân nhóm theo `Tag`, sắp xếp theo mức độ khẩn cấp (`Urgency`) và đồng bộ dữ liệu hai chiều qua file CSV/TXT chuẩn Notion.

---

## 1. Tính năng chính

- **Hiển thị tối giản bằng mã HEX 8 số:** Mỗi Gantt item được gán một mã định danh HEX ngẫu nhiên gồm 8 ký tự trên thanh tiến độ để giữ giao diện timeline gọn gàng; nhấn trực tiếp vào item để xem toàn bộ thông tin chi tiết ở bảng bên dưới.
- **Định tuyến Dependency không trùng lặp:** Tự động phân tách cổng gắn và làn đường vuông góc cho các liên kết `Blocked by` / `Blocking`, đảm bảo các mũi tên không đè lên nhau.
- **Tương thích Notion CSV / TXT:** Hỗ trợ Import và Export theo đúng cấu trúc cột của Notion (`Name`, `Blocked by`, `Blocking`, `Date`, `Note`, `Tags`, `Urgency`).
- **Tự động nạp dữ liệu qua CLI:** Cho phép truyền trực tiếp đường dẫn file `.txt`, `.csv` hoặc `.tsv` khi khởi chạy từ terminal.
- **Grouping & Sorting linh hoạt:** Gom nhóm công việc theo `Tag` chính và sắp xếp theo mức `Urgency` (`Cao → Thấp` hoặc `Thấp → Cao`).
- **Dark Mode & Zoom:** Hỗ trợ chuyển đổi giao diện Sáng/Tối và phóng to/thu nhỏ trục thời gian theo ngày.

---

## 2. Yêu cầu & Cài đặt

- **Python:** 3.8 trở lên
- **Thư viện:** Chỉ sử dụng thư viện chuẩn của Python (`tkinter`, `csv`, `argparse`, `datetime`, `random`) — không cần cài đặt thêm package qua `pip`.

*(Lưu ý trên Linux: nếu chưa có Tkinter, cài đặt qua package manager của hệ thống, ví dụ `sudo apt install python3-tk`).*

---

## 3. Hướng dẫn sử dụng

### 3.1. Khởi chạy ứng dụng

**Mở giao diện mặc định (với dữ liệu mẫu):**
```bash
python gantt_notion.py
```

**Truyền file `.txt` / `.csv` để tự động import khi mở:**
```bash
python gantt_notion.py data.txt
```

**Kết hợp các tùy chọn dòng lệnh (CLI):**
```bash
python gantt_notion.py data.txt --dark --group-tag --sort-urgency desc
```

| Tham số | Mô tả |
| :--- | :--- |
| `file` | Đường dẫn file `.txt`, `.csv` hoặc `.tsv` cần tự động nạp |
| `--dark` | Khởi chạy ở chế độ Dark Mode |
| `--group-tag` | Tự động bật gom nhóm theo Tag |
| `--sort-urgency` | Thứ tự sắp xếp theo Urgency: `none`, `desc` (Cao → Thấp), `asc` (Thấp → Cao) |

### 3.2. Định dạng dữ liệu chuẩn Notion

File `.csv` (phân cách dấu `,`) hoặc `.txt`/`.tsv` (phân cách dấu `Tab`) cần có dòng tiêu đề gồm các cột:

```csv
Name	Blocked by	Blocking	Date	Note	Tags	Urgency
Khởi tạo hệ thống		Thiết kế DB, API Auth	2026-04-01 → 2026-04-03	Setup repo	Core, Setup	Critical
Thiết kế DB	Khởi tạo hệ thống	API Auth	2026-04-03 → 2026-04-05	Tạo schema	Backend	High
API Auth	Khởi tạo hệ thống, Thiết kế DB		2026-04-05 → 2026-04-08	JWT & RBAC	Backend	Medium
```

**Quy ước cột:**
- **Name:** Tên công việc (duy nhất để làm khóa liên kết dependency).
- **Blocked by / Blocking:** Tên các công việc liên quan, phân tách bằng dấu phẩy `,`.
- **Date:** Hỗ trợ định dạng một ngày (`2026-04-01`) hoặc khoảng ngày (`2026-04-01 → 2026-04-05`, `April 1, 2026 → April 5, 2026`).
- **Tags:** Danh sách tag phân tách bằng dấu phẩy (tag đầu tiên được dùng làm nhóm chính khi bật `Group theo Tag`).
- **Urgency:** `Critical`, `High`, `Medium`, `Low`.

### 3.3. Thao tác trên giao diện

- **Click vào thanh mã HEX:** Tô sáng item được chọn, làm nổi bật mũi tên **Blocked by** (màu đỏ) và **Blocking** (màu xanh dương), đồng thời hiển thị chi tiết bên dưới.
- **Thêm / Sửa / Xóa Item:** Chỉnh sửa trực tiếp dữ liệu và liên kết ngay trên app, sau đó nhấn **Export CSV (Notion)** để lưu cục bộ hoặc nhập lại vào Notion.
- **Cuộn biểu đồ:** Cuộn chuột để di chuyển lên/xuống; giữ `Shift + Cuộn chuột` để di chuyển trái/phải theo trục thời gian (trục thời gian luôn được ghim cố định ở phía trên).

---

## 4. Nguyên tắc quản lý thời gian hiệu quả với Biểu đồ Gantt

### 4.1. Chia nhỏ công việc theo cấu trúc WBS (Work Breakdown Structure)
- Không tạo một Gantt item kéo dài nhiều tuần/tháng vì rất khó đo lường tiến độ.
- Chia nhỏ mỗi đầu việc sao cho thời lượng nằm trong khoảng **1 đến 5 ngày**, có đầu ra rõ ràng để dễ kiểm soát trên trục thời gian.

### 4.2. Xác định rõ Dependency & Đường găng (Critical Path)
- Luôn khai báo đầy đủ quan hệ `Blocked by` và `Blocking` cho các công việc có tính tuần tự.
- **Đường găng** là chuỗi công việc phụ thuộc dài nhất quyết định ngày hoàn thành toàn dự án. Mọi sự chậm trễ trên đường găng sẽ làm trễ hạn chung.
- **Tránh phụ thuộc vòng (Circular Dependency):** Không để `Task A` chặn `Task B` và `Task B` lại chặn ngược `Task A`.

### 4.3. Ưu tiên theo ma trận Tác động × Urgency
- Khi sử dụng chế độ **Sort Urgency: Cao → Thấp**, ưu tiên xử lý trước những task vừa có mức `Critical` / `High`, vừa có nhiều mũi tên `Blocking` đi ra (điểm nghẽn cổ chai của cả nhóm).
- Hạn chế gắn nhãn `Critical` cho tất cả mọi việc — giữ tối đa ~15–20% công việc ở mức `Critical` để độ ưu tiên có giá trị thực tế.

### 4.4. Gom nhóm theo Tag để cân bằng tải theo mảng
- Bật **Group theo Tag** (ví dụ: `Core`, `Backend`, `Frontend`, `QA`) để nhìn thấy khối lượng công việc song song trong cùng một mảng.
- Nếu nhiều thanh trong cùng một nhóm `Tag` xếp chồng lên nhau trong cùng một khoảng ngày, đó là dấu hiệu quá tải cục bộ — cần dãn lịch hoặc điều phối thêm nguồn lực.

### 4.5. Luôn chừa khoảng đệm thời gian (Buffer Time)
- Tránh xếp các công việc phụ thuộc nối đuôi nhau sát 100% thời gian mà không có khoảng hở.
- Nên chừa **15–20% thời gian đệm** trước các cột mốc bàn giao quan trọng hoặc sau các task có rủi ro kỹ thuật cao.

### 4.6. Tách biệt "Góc nhìn tổng quan" và "Chi tiết thực thi"
- Trong quá trình theo dõi tiến độ tổng thể, tên task quá dài dễ làm rối biểu đồ. Hãy tận dụng cách hiển thị mã định danh **HEX 8 số** của Gantrack để quan sát thuần túy nhịp điệu thời gian và luồng phụ thuộc; chỉ click vào thanh công việc khi cần đọc `Note` và chi tiết triển khai.

### 4.7. Rà soát và cập nhật định kỳ
- Biểu đồ Gantt chỉ có giá trị khi phản ánh đúng thực tế. Hãy kiểm tra và cập nhật `Date` / trạng thái phụ thuộc ít nhất **2 lần/tuần** (hoặc đầu mỗi sprint), sau đó Export ra file `.csv` / `.txt` để lưu lịch sử phiên bản.