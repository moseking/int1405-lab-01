# INT1405 · Chương 01 — Client-Server Form-Validation Split Layout

[Bài tập lý thuyết](BTLec1/Lect1_BTLyThuyet.docx) · [Mã nguồn](BTLec1/lab/) · [Lab Report](BTLec1/reports/Lecture01_Lab_Report.docx) · [Hướng dẫn chi tiết](BTLec1/README.md) · [Vết demo](BTLec1/verification/demo.log) · [Ảnh chạy](BTLec1/verification/powershell.png)

## A. Thông tin học phần và sinh viên

| Nội dung | Thông tin |
|---|---|
| Trường | Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh |
| Khoa | Công nghệ Thông tin 2 |
| Học phần | INT1405 Hệ thống Phân tán |
| Học kỳ và nhóm lớp | Học kỳ 1, năm học 2026–2027 · Nhóm 2 |
| Họ và tên | Lương Thị Như Huỳnh |
| Mã sinh viên | N23DCCN096 |
| Email trường | n23dccn096@student.ptithcm.edu.vn |

## B. Bài tập chương 01

Đo số lần trình duyệt phải chờ phản hồi khi đăng ký. So sánh cùng một biểu mẫu với hai chế độ gửi mọi yêu cầu và chặn lỗi định dạng ngay trên máy người dùng.

### Yêu cầu được giao

> Design a client-server split architecture offloading input validation to the client to hide WAN latency.

> Architecture diagram, latency-hiding rationale, client/server interface split.

**Công nghệ theo đề** — Architecture / Web (JS + HTTP).

Trình duyệt → kiểm tra JS → HTTP/JSON → Flask. Giao diện thu username, email, password và confirm_password. Ở chế độ local, dữ liệu sai dừng tại trình duyệt. Dữ liệu qua kiểm tra hoặc nhập ở chế độ traditional đi tới POST /api/register. Flask trả về ok, errors và mã HTTP. Giao diện gắn lỗi với từng ô.

~~~mermaid
flowchart LR
    A[Biểu mẫu] --> B{Kiểm tra tại trình duyệt}
    B -->|Lỗi định dạng| C[Báo lỗi tại ô nhập]
    B -->|Hợp lệ| D[POST /api/register]
    A -->|Chế độ truyền thống| D
    D --> E[Flask kiểm tra lại]
    E -->|200 hoặc 422| A
~~~

### Cài đặt trên Windows

Dùng Python 3.11 trở lên và PowerShell. Các lệnh đã được thử với Python 3.14.3. Cần Chrome để chạy kiểm thử giao diện. Cài các gói từ requirements.txt trong môi trường ảo riêng.

Tải mã nguồn bằng Git và chuyển vào thư mục gốc của repo. Nếu đã giải nén mã nguồn, mở PowerShell tại thư mục chứa README này và bỏ qua khối đầu.

~~~powershell
git clone https://github.com/moseking/int1405-lab-01.git
Set-Location .\int1405-lab-01
~~~

Từ thư mục gốc của repo, chạy lần lượt các khối sau trong cùng cửa sổ PowerShell.

~~~powershell
Set-Location -LiteralPath .\BTLec1
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
~~~

### Chạy chương trình

~~~powershell
.\.venv\Scripts\python.exe -B -m lab.api_demo
~~~

### Chạy demo trên PowerShell

Trong phiên PowerShell ở ảnh dưới, `python` trỏ tới trình thông dịch của môi trường ảo. Các lệnh phía trên dùng đường dẫn đầy đủ tới trình thông dịch này.

![So sánh số POST ở hai chế độ trên PowerShell](BTLec1/verification/powershell.png)

Flask nhận một POST khi email sai ở chế độ truyền thống. Với kiểm tra tại trình duyệt, cùng lỗi đó bị chặn trước khi gửi.

[Mở giao diện đăng ký](BTLec1/lab/screenshots/form.png) · [Thử gửi trực tiếp tới Flask](BTLec1/lab/screenshots/direct-api.png)

![Phản hồi của biểu mẫu](BTLec1/lab/screenshots/client.png)

### Kiểm thử

~~~powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s lab/tests -v
~~~

Bộ kiểm thử có **19/19 ca đạt**. [Nhật ký kiểm thử](BTLec1/verification/tests.log) · [Kết quả 19 kiểm thử](BTLec1/verification/powershell-tests.png)

### Tiêu chí và minh chứng

| Tiêu chí | Trọng số | Yêu cầu của đề | Bằng chứng |
|---|---:|---|---|
| Architecture & Latency-Hiding Rationale | 40% | Clear justification of client-side validation to minimize synchronous RTTs. | Email sai tạo 1 POST ở traditional và 0 ở local. Trình duyệt đo riêng thời gian phản hồi. |
| Client-Server Split & Interface Design | 35% | Well-defined boundary between client validation and server authoritative checks. | Dữ liệu đúng trả 200. Server trả 422 cùng tên trường sai khi nhận email lỗi. |
| Edge-Case & Security Considerations | 25% | Addresses server-side re-validation to prevent client tampering. | Gửi trực tiếp client_valid=true vẫn nhận 422. Test kiểm tra giới hạn 16 KiB và độ dài Unicode. |

### Giới hạn

Kiểm tra sớm giảm thời gian chờ khi có lỗi định dạng. Mức giảm phụ thuộc tỷ lệ dữ liệu sai. Độ trễ được chèn trên loopback, chưa đại diện cho WAN. Ứng dụng không lưu tài khoản. Quyết định cuối cùng luôn thuộc máy chủ.
