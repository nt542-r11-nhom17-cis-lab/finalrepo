# Chính sách đầu vào build của finalrepo

Danh sách đầu vào khai báo trực tiếp nằm ở
[.github/dependency-policy.json](../../.github/dependency-policy.json).
Job **Enforce approved dependency policy** kiểm trên PR nhắm vào main và khi push
main. Job dùng token chỉ đọc nội dung repo.

| Đầu vào | Điều kiện kiểm |
| --- | --- |
| Dockerfile, job container và service container | Image bên ngoài phải có SHA-256 và nằm trong danh sách. Dockerfile giữ bản Alpine 3.19 đã dùng. |
| GitHub-hosted runners | Kiểm label theo danh sách. GitHub quản lý cập nhật image phía sau label. |
| GitHub Actions và workflow tái sử dụng | Tham chiếu phải là SHA đầy đủ và nằm trong danh sách. Các input chỉ định phiên bản hoặc nguồn đã khai báo phải khớp. |
| Gitleaks 8.18.4 | Kiểm SHA-256 của archive từ bản phát hành upstream trước khi giải nén. |
| Probe HTTPS trong runner-check | Cho phép đoạn probe HEAD đã rà. Lượt tải trực tiếp mà bộ kiểm nhận diện phải đi qua cơ chế kiểm digest. |

Bộ kiểm dùng Python và gói PyYAML do image Ubuntu 24.04 cung cấp. Phạm vi kiểm
gồm Dockerfile, cấu hình workflow trong repo và lượt tải trực tiếp được khai báo.
Các workflow quét hiện có xử lý scanner, gói trong hosted runner và các feed thay
đổi của nhà cung cấp.

Các lệnh sau chạy kiểm tra và fixture từ gốc repo.

    python3 scripts/check-dependency-policy.py
    python3 -m unittest discover -s tests -v

Ca hợp lệ dùng Dockerfile và workflow thực tế. Ca từ chối kiểm image, action SHA,
runner label, phiên bản tool, tải trực tiếp ngoài policy và archive sai checksum.
Khi cập nhật đầu vào, ghi nguồn và phiên bản trong PR rồi lưu kết quả check cùng
SHA commit được duyệt.

[Alpine trên Docker Hub](https://hub.docker.com/_/alpine) ·
[Bản phát hành và checksums của Gitleaks](https://github.com/gitleaks/gitleaks/releases/tag/v8.18.4)
