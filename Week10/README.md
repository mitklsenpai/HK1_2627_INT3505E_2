# Week10 · Service Operation

Các lab tương ứng với ba bài nộp ở slide 23. Slides 13–14 và 18
hướng dẫn phần bảo mật và metrics. VM public và bài triển khai tổng hợp
ở slide 22 cần hạ tầng riêng nên được bỏ qua.

Chạy các lệnh từ thư mục gốc repo bằng PowerShell và dùng `.venv` hiện có.

## Lab 1 · Change strategy

```powershell
Push-Location Week10/lab1
../../.venv/Scripts/python.exe -m pytest -q
Pop-Location
```

[Workflow](../.github/workflows/week10-lab1.yml) chạy test, build image
theo Git SHA và gọi `/health` qua cổng container. Dockerfile dùng
multi-stage build và chạy Gunicorn dưới UID không phải root. Workflow
được đặt ở thư mục GitHub Actions cấp repo để GitHub nhận diện. [Ảnh chạy pytest](../proof_images/Week10/lab1/pytest.png).

## Lab 2 · API security

[Week6](../Week6/openapi.yaml) mô tả đăng nhập, JWT, scope và quyền sở hữu bài viết.
Lab này hiện thực luồng access token và mở rộng thành CRUD, dựa trên CRUD
[Week3](../Week3/Lab1/app.py). `/auth/refresh` thuộc đặc tả Week6 và ở ngoài
phạm vi demo access token này.

```powershell
.venv/Scripts/python.exe -m pip install -r Week10/lab2/requirements.txt
$env:JWT_SECRET = .venv/Scripts/python.exe -c "import secrets; print(secrets.token_hex(32))"
$env:DEMO_PASSWORD = .venv/Scripts/python.exe -c "import secrets; print(secrets.token_urlsafe(24))"
.venv/Scripts/python.exe -m flask --app Week10.lab2.app run --port 8011 --cert adhoc
```

Gọi `POST /auth/login` với JSON gồm `username` (`alice` hoặc `bob`) và
`password` từ `DEMO_PASSWORD`. Dùng access token trong header Bearer để gọi
`POST /posts` với `title` và `content`, sau đó dùng ID để GET, PATCH hoặc DELETE.
Dùng `curl.exe -k` với chứng chỉ tự ký trên localhost. Có thể đặt `POSTS_DB`
trỏ đến tệp SQLite khác để chạy lại với dữ liệu sạch.
Hai tài khoản dùng chung mật khẩu demo. Bộ đếm rate limit nằm trong bộ nhớ
của một tiến trình và sẽ đặt lại khi restart.

- [HTTPS, JWT và kiểm tra JSON](../proof_images/Week10/lab2/01_https_jwt_validation.png)
- [CRUD, quyền sở hữu và rate limit](../proof_images/Week10/lab2/02_crud_rate_limit.png)

## Lab 3 · RED metrics

```powershell
.venv/Scripts/python.exe -m pip install -r Week10/lab3/requirements.txt
.venv/Scripts/python.exe -m flask --app Week10.lab3.app run --port 8010
```

Gọi `GET /health`, `POST /orders` và `GET /metrics` qua loopback.
Nếu có Prometheus và Grafana cục bộ, chạy Prometheus với
`--config.file=Week10/lab3/prometheus.yml` và
`--web.listen-address=127.0.0.1:9090`. Provision datasource từ
`grafana-datasource.yml`, rồi import `dashboard.json`.

SLI là tỷ lệ request phục vụ không trả 5xx, tách khỏi lượt scrape.
SLO là 99% trong 30 ngày, cho phép tối đa 1% request lỗi. Alert phát khi
tỷ lệ 5xx trên 1% với ít nhất 100 request trong cửa sổ 5 phút và
điều kiện duy trì 5 phút. Bốn panel hiển thị request/s, 5xx%, p95 latency
và 4xx%. Tỷ lệ 4xx/5xx không có giá trị khi không có traffic.

[Ảnh endpoint metrics](../proof_images/Week10/lab3/01_exporter_metrics.png).
