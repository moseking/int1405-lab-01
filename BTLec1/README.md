# Lecture 01 · Architecting Latency Hiding

**Attendance · Lab 01**

[Thuyết minh theo rubric](reports/Lecture01_Thuyet_Minh_Lab.docx) · [Vết chạy](verification/demo.log) · [Ảnh log](verification/trace.png)

Đo số lần trình duyệt phải chờ phản hồi khi đăng ký. So sánh cùng một biểu mẫu với hai chế độ gửi mọi yêu cầu và chặn lỗi định dạng ngay trên máy người dùng.

Trình duyệt → kiểm tra JS → HTTP/JSON → Flask. Giao diện thu username, email, password và confirm_password. Ở chế độ local, dữ liệu sai dừng tại trình duyệt. Dữ liệu qua kiểm tra hoặc nhập ở chế độ traditional đi tới POST /api/register. Flask trả về ok, errors và mã HTTP. Giao diện gắn lỗi với từng ô.

Demo tự mở Flask và Chrome chạy nền. Dùng [api_demo.py](lab/api_demo.py) để đối chiếu sự kiện của form với số POST Flask nhận. Dữ liệu form không được ghi vào vết này.

## Chạy nhanh và kiểm tra

Mở PowerShell mới tại thư mục BTLec1. Dùng Python 3.11 trở lên. Cần Chrome cho kiểm thử trình duyệt. Hai lệnh tạo môi trường và cài gói chỉ cần chạy lần đầu.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -B -m lab.api_demo
.\.venv\Scripts\python.exe -B -m unittest discover -s lab/tests -v
~~~

**Kết quả đã kiểm tra** trên Windows 11 với Python 3.14.3 là 19/19 ca đạt. Xem [kiểm thử](verification/tests.log).

- **Kiến trúc và RTT (40%)** — Email sai tạo 1 POST ở traditional và 0 ở local. Trình duyệt đo riêng thời gian phản hồi.
- **Giao diện HTTP (35%)** — Dữ liệu đúng trả 200. Server trả 422 cùng tên trường sai khi nhận email lỗi.
- **Biên và bảo mật (25%)** — Gửi trực tiếp client_valid=true vẫn nhận 422. Test kiểm tra giới hạn 16 KiB và độ dài Unicode.

## Giới hạn của demo

Kiểm tra sớm giảm thời gian chờ khi có lỗi định dạng. Mức giảm phụ thuộc tỷ lệ dữ liệu sai. Độ trễ được chèn trên loopback, chưa đại diện cho WAN. Ứng dụng không lưu tài khoản. Quyết định cuối cùng luôn thuộc máy chủ.

Các ví dụ bên dưới dùng cửa sổ PowerShell mới tại thư mục được chỉ định. Thư mục verification lưu lần chạy theo bảng chấm. Các log cũ được giữ để đối chiếu.

**Mục tiêu.** Dùng một biểu mẫu đăng ký để đo chi phí chờ máy chủ thông báo lỗi và số lượt gửi tránh được khi JavaScript kiểm tra trước. [Bài lý thuyết](Lect1_BTLyThuyet.docx) trả lời bốn câu ôn tập. [Thuyết minh Lab](reports/Lecture01_Thuyet_Minh_Lab.docx) và [báo cáo đo hiệu năng](reports/Lecture01_Lab_Report.docx) trình bày cách triển khai và kết quả đo.

## Chạy trên Windows PowerShell

Dùng Python 3.11 trở lên. Lần chạy được ghi trong báo cáo dùng Windows 11 x64, Python 3.14.3, Flask 3.1.3, Playwright 1.66.0 và Chrome 158. Chỉ cần kết nối Internet lúc cài các gói nếu máy chưa có sẵn. Các tệp HTML, CSS và JavaScript được phục vụ tại máy.

~~~powershell
# Mở PowerShell tại BTLec1
python -m venv .venv
$py = '.\.venv\Scripts\python.exe'
& $py -m pip install -r .\requirements.txt
& $py -B -m lab.backend.server
~~~

Giữ cửa sổ chạy máy chủ. Mở [biểu mẫu](http://127.0.0.1:5000/) trên trình duyệt. Dừng máy chủ bằng Ctrl+C. Nếu cổng 5000 bận, chạy lệnh dưới thay cho lệnh cuối và truy cập [cổng 5050](http://127.0.0.1:5050/).

~~~powershell
& $py -B -m flask --app lab.backend.server:create_app run --host 127.0.0.1 --port 5050
~~~

Chỉ dùng dữ liệu mẫu. Ứng dụng chạy qua HTTP trên loopback, kiểm tra định dạng và không lưu tài khoản. Nút **Đặt lại** xóa bộ đếm của trang, giữ dữ liệu đã nhập. Bộ đếm gộp hai chế độ cho đến khi đặt lại hoặc tải lại trang.

## Demo trên lớp

1. Chọn **Traditional Network**, đặt **500 ms**, bấm **Điền mẫu** và sửa email thành `anh@`. Bấm **Kiểm tra đăng ký**. Quan sát HTTP 422, lỗi ngay dưới email, một lượt gửi và một lượt máy chủ nhận.
2. Bấm **Đặt lại**, chọn **Latency Hiding** rồi gửi lại cùng dữ liệu sai. Bộ đếm ghi một lượt chặn, không có POST. Dấu gạch ngang ở hai số đo HTTP và xử lý thể hiện không có mẫu đo.
3. Giữ **Latency Hiding**, bấm **Điền mẫu** và gửi. HTTP 200 chứng minh dữ liệu hợp lệ vẫn đi đến Flask. Thử tiếp tên rỗng, hai mật khẩu khác nhau hoặc nhiều lỗi cùng lúc.
4. Mở [trang kiểm tra trực tiếp](http://127.0.0.1:5000/assets/probe.html). Bấm **Gửi thẳng đến API**. Trang này bỏ qua mã kiểm tra biểu mẫu, gửi email sai kèm `validated=true` và hiển thị JSON phản hồi. Máy chủ vẫn từ chối với HTTP 422.
5. Giữ biểu mẫu đã tải, dừng Flask rồi thử lại ở chế độ kiểm tra trước. Lỗi định dạng vẫn hiện tại chỗ. Dữ liệu đúng dẫn đến thông báo chưa xác nhận được kết quả. Khởi động lại Flask để demo tiếp.

## Kiểm thử và đo lại

Chạy khối sau trong PowerShell tại thư mục dự án. Công cụ tự mở máy chủ tạm trên cổng trống và trình duyệt nền riêng, độc lập với máy chủ demo. Mặc định dùng Chrome đã cài. Nếu chỉ có Microsoft Edge, chạy `$env:LAB_BROWSER = 'msedge'` trước khi kiểm thử. Để quay lại Chrome, đặt `$env:LAB_BROWSER = 'chrome'`.

~~~powershell
# Mở PowerShell tại BTLec1
$py = '.\.venv\Scripts\python.exe'
& $py -B -m unittest discover -s lab/tests -v 2>&1 | Tee-Object -FilePath .\lab\results\tests-latest.log
if ($LASTEXITCODE -ne 0) { throw 'Kiểm thử chưa đạt' }
& $py -B -m lab.benchmark --repeats 5
& $py -B -m lab.evidence
Import-Csv .\lab\results\latest\comparison.csv | Format-Table delay_ms,mode,sent,blocked,arrived,feedback_ms
Get-Content -Raw .\lab\results\latest\summary.json | ConvertFrom-Json | Select-Object -ExpandProperty overall | ConvertTo-Json -Depth 5
~~~

Kết quả mới vào `lab/results/latest` và `lab/screenshots/latest`. Tùy chọn `--out` của hai mô-đun nhận một thư mục khác nếu muốn giữ nhiều lần chạy. Các tệp nằm ngay trong `results` và `screenshots` là bằng chứng dùng cho báo cáo.

## Kiến trúc và API

- **Traditional Network** gửi cả dữ liệu sai bằng POST. Máy chủ kiểm tra và trả lỗi theo trường.
- **Latency Hiding** kiểm tra bốn trường bằng JavaScript trước khi gọi `fetch`. Nếu có lỗi, trang chỉ cập nhật thông báo. Dữ liệu qua bước kiểm tra vẫn đi tới cùng API.
- **Flask** phục vụ trang và nhận `POST /api/register` với `Content-Type: application/json`. Bốn trường chuỗi là `username`, `email`, `password` và `confirm_password`. Tên phải còn ký tự sau khi bỏ khoảng trắng hai đầu, email có dạng cơ bản như `anh@example.org`, mật khẩu ít nhất 8 ký tự và xác nhận phải khớp. `delay_ms` nhận số nguyên 100, 300 hoặc 500, mặc định 300.
- Máy chủ tự kiểm tra, trả HTTP 200 hoặc 422 kèm `ok`, `errors`, `arrival_id`, `delay_ms` và `processing_ms`. JSON sai hoặc mức trễ sai trả 400, dữ liệu quá 16 KiB trả 413, nội dung không phải JSON trả 415. Giao diện đếm xác nhận có `arrival_id`. Nếu mất phản hồi, bộ đếm trên trang có thể thiếu lượt đã tới. Trong phép đo, công cụ đọc trực tiếp bộ đếm riêng của Flask.

## Cách đo và đọc kết quả

Mỗi mức trễ chạy 5 lần cho từng tình huống ở từng chế độ. Năm tình huống là hợp lệ, sai email, trống tên, xác nhận không khớp và sai nhiều trường. Hai chế độ dùng cùng đầu vào theo từng cặp, đổi thứ tự chạy để hạn chế ảnh hưởng thứ tự. Chạy tuần tự, không tính tải trang, điền dữ liệu hoặc chụp ảnh vào thời gian đo. Flask chờ thêm một lần cho mỗi POST. Mức chờ này mô phỏng độ trễ, không phải RTT đo trên WAN.

| Chỉ số | Traditional Network | Latency Hiding |
|---|---:|---:|
| Lượt thử | 75 | 75 |
| POST gửi / tới Flask | 75 / 75 | 15 / 15 |
| Chặn trước khi gửi | 0 | 60 |
| Phản hồi trung bình, ms | 308,97 | 61,94 |
| Phản hồi khi nhập sai, ms | 308,90 | 0,24 |
| Phản hồi khi nhập đúng, ms | 309,27 | 308,75 |
| HTTP trung bình mỗi POST, ms | 308,32 | 308,11 |
| Phân tích JSON và kiểm tra mỗi POST, ms | 0,0342 | 0,0287 |

**Thời gian phản hồi trung bình theo mức trễ mô phỏng.** Nhãn bên trái là mức chờ thêm tại Flask, số trên mỗi thanh là thời gian phản hồi trung bình tại giao diện theo mili giây.

![Thời gian phản hồi trung bình tại giao diện theo mức trễ mô phỏng](lab/results/feedback.png)

- `feedback_ms` đo bằng `performance.now()` từ lúc xử lý sự kiện gửi tới khi cập nhật kết quả và lỗi trong DOM. Phép đo dừng trước khi vẽ lại màn hình. Mọi lượt đều có mẫu này.
- `sent_at` và `received_at` là mốc UTC ở trình duyệt. `http_ms` đo bằng đồng hồ đơn điệu từ lúc gọi `fetch` đến khi đọc xong nội dung phản hồi. Số này bao gồm cả chờ mô phỏng và chi phí HTTP.
- `processing_ms` dùng `perf_counter_ns` của Python để đo từ lúc bắt đầu phân tích JSON đến khi kiểm tra xong dữ liệu, không tính đọc thân yêu cầu, khoảng chờ mô phỏng và gửi phản hồi. Lượt bị chặn để trống các trường HTTP và xử lý, loại khỏi trung bình tương ứng.
- Mỗi lượt đối chiếu sự kiện POST của trình duyệt, thay đổi bộ đếm Flask và mã tiếp nhận. Công cụ dừng nếu thiếu lượt, sai kết quả hoặc sai số đếm. Chỉ tính POST đăng ký, không tính GET tải tài nguyên.

Trong bộ thử này, giảm 60/75 POST (80%) do bốn tình huống sai trên năm tình huống. Thời gian phản hồi trung bình giảm 247,03 ms, riêng lượt sai giảm 308,66 ms. Hai nhóm yêu cầu đến máy chủ có thành phần khác nhau. Kết quả không chứng minh mỗi POST được Flask xử lý nhanh hơn. Tỷ lệ sai và độ trễ thực tế sẽ ảnh hưởng mức lợi ích.

## Tệp và minh chứng

| Vị trí | Nội dung |
|---|---|
| `Lect1_BTLyThuyet.docx` | Bốn câu hỏi, ví dụ, kết luận và bảng ôn tập |
| `reports/Lecture01_Lab_Report.docx` | Báo cáo, sơ đồ, ảnh, số đo và tám giả định sai |
| `lab/backend/server.py`, `lab/frontend/` | Flask và giao diện HTML, CSS, JavaScript |
| `lab/browser.py`, `lab/tests/` | Bộ dữ liệu, trình duyệt, máy chủ tạm và 19 kiểm thử |
| `lab/benchmark.py`, `lab/evidence.py` | Đo hiệu năng và chụp minh chứng riêng |
| [tests.log](lab/results/tests.log) | Bản lưu cũ gồm 11 kiểm thử phía máy chủ và 6 kiểm thử trình duyệt |
| [attempts.csv](lab/results/attempts.csv) | 150 lượt đo, trạng thái, bộ đếm và mốc thời gian |
| [comparison.csv](lab/results/comparison.csv), [summary.json](lab/results/summary.json) | Bảng theo mức trễ, chỉ số từng tình huống, chênh lệch và môi trường |
| [Ảnh giao diện](lab/screenshots/form.png), [chặn tại Client](lab/screenshots/client.png), [lỗi tại Server](lab/screenshots/server.png), [gửi thẳng đến API](lab/screenshots/direct-api.png) | Ảnh chạy riêng, có [dữ liệu kiểm tra](lab/screenshots/trace.json) |

## Đối chiếu Lecture 01

Nguồn là Lect01_Overview.pdf (tài liệu môn học). Tính trang bìa là trang PDF thứ nhất.

- [x] **Concept Review**, trang 20. Đủ bốn câu hỏi trong tài liệu lý thuyết.
- [x] **The Transparency Matrix** và **The Physical Limits of Transparency**, trang 5–6. Bảy dạng trong suốt và bốn xung đột.
- [x] **Scalability Dimensions & Centralization Pitfalls**, trang 8. Bốn nguyên tắc và phân tích đồng hồ trung tâm.
- [x] **Openness & The Separation Principle**, trang 7. Chính sách, cơ chế, giao diện và thay thế thành phần.
- [x] **Self-Management** và **Astrolabe**, trang 17–18. Giám sát, tổng hợp phân cấp, phân tích và hành động.
- [x] **Architecting Latency Hiding**, trang 21. Biểu mẫu phía máy chủ, kiểm tra trước tại trình duyệt, xác minh độc lập và đo hai chế độ.
- [x] **8 False Assumptions**, trang 9. Mục 6 của báo cáo phân biệt tác động trực tiếp, gián tiếp và các giả định ngoài phạm vi.
- [x] **Kiểm chứng**. Có nhật ký kiểm thử, dữ liệu gốc, bảng, biểu đồ, ảnh chụp thật và hướng dẫn demo.
