# INT1405 · Chương 01 — Client-Server Form-Validation Split Layout

[Bài tập lý thuyết](BTLec1/Lect1_BTLyThuyet.docx) · [Mã nguồn](BTLec1/lab/) · [Lab Report](BTLec1/reports/Lecture01_Lab_Report.docx) · [Hướng dẫn chi tiết](BTLec1/README.md) · [Vết demo](BTLec1/verification/demo.log) · [Xem 9 ảnh](#minh-chứng-thực-nghiệm)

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

### Kiểm thử

~~~powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s lab/tests -v
~~~

Bộ kiểm thử có **19/19 ca đạt**. [Nhật ký kiểm thử](BTLec1/verification/tests.log)

### Tiêu chí và minh chứng

| Tiêu chí | Trọng số | Yêu cầu của đề | Bằng chứng |
|---|---:|---|---|
| Architecture & Latency-Hiding Rationale | 40% | Clear justification of client-side validation to minimize synchronous RTTs. | Email sai tạo 1 POST ở traditional và 0 ở local. Trình duyệt đo riêng thời gian phản hồi. |
| Client-Server Split & Interface Design | 35% | Well-defined boundary between client validation and server authoritative checks. | Dữ liệu đúng trả 200. Server trả 422 cùng tên trường sai khi nhận email lỗi. |
| Edge-Case & Security Considerations | 25% | Addresses server-side re-validation to prevent client tampering. | Gửi trực tiếp client_valid=true vẫn nhận 422. Test kiểm tra giới hạn 16 KiB và độ dài Unicode. |

### Giới hạn

Kiểm tra sớm giảm thời gian chờ khi có lỗi định dạng. Mức giảm phụ thuộc tỷ lệ dữ liệu sai. Độ trễ được chèn trên loopback, chưa đại diện cho WAN. Ứng dụng không lưu tài khoản. Quyết định cuối cùng luôn thuộc máy chủ.

### Minh chứng thực nghiệm

Trong ảnh PowerShell, lệnh `python` sử dụng trình thông dịch của môi trường ảo đã cài ở bước trên.

#### Kiểm tra biểu mẫu

![Đăng ký hợp lệ](BTLec1/lab/screenshots/form.png)

**Hình 1.** Máy chủ nhận một POST và trả HTTP 200 cho biểu mẫu hợp lệ.

![Kiểm tra tại máy chủ](BTLec1/lab/screenshots/server.png)

**Hình 2.** Ở chế độ truyền thống, email sai vẫn đi qua mạng. Máy chủ trả HTTP 422.

![Chặn lỗi tại trình duyệt](BTLec1/lab/screenshots/client.png)

**Hình 3.** Với Latency Hiding, trình duyệt chặn email sai trước khi gửi HTTP.

![Chi tiết lỗi email](BTLec1/lab/screenshots/client-detail.png)

**Hình 4.** Ô email báo lỗi ngay tại chỗ. Bộ đếm ghi một lượt bị chặn và máy chủ nhận 0 yêu cầu.

#### Yêu cầu gửi tới Flask

![Gửi thẳng đến API](BTLec1/lab/screenshots/direct-api.png)

**Hình 5.** Dù bên gửi tự khai validated = true, Flask vẫn kiểm tra email và trả HTTP 422.

![So sánh hai chế độ](BTLec1/verification/powershell.png)

**Hình 6.** Với cùng lỗi email, chế độ truyền thống gửi một POST, còn kiểm tra tại trình duyệt gửi 0 POST.

![Nhật ký phản hồi HTTP](BTLec1/verification/trace.png)

**Hình 7.** Dữ liệu hợp lệ nhận 200, các trường sai nhận 422 và yêu cầu sai cấu trúc nhận 400.

#### Độ trễ và kiểm thử

![Biểu đồ thời gian phản hồi](BTLec1/lab/results/feedback.png)

**Hình 8.** Ở mức trễ mô phỏng 300 ms, thời gian phản hồi trung bình giảm từ 309,28 ms xuống 62,16 ms khi trình duyệt kiểm tra trước.

![Kết quả kiểm thử biểu mẫu](BTLec1/verification/powershell-tests.png)

**Hình 9.** Cả 19 ca kiểm thử đều đạt, gồm cả các yêu cầu gửi trực tiếp đến API.
