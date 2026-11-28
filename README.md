# CIS GitHub Benchmark — Combined Lab

Bản gộp độc lập của hai lab, phục vụ thực hành CIS GitHub Benchmark v1.2.0. Hai repository nguồn không bị thay đổi.

## Nguồn
- https://github.com/NT542-R11-Nhom-17-D-an/NT542.R11---Nhom-17---Do-an
- https://github.com/dtk01062006/cis-github-actions-lab

Commit nguồn: [sources.json](docs/integration/sources.json).

## Workflow
| File | Chức năng | Kích hoạt |
|---|---|---|
| app-build.yml | Tạo đầu ra build mô phỏng | Push main |
| cis-scanners.yml | Gitleaks, Actionlint, Trivy | Push/PR vào main |
| pipeline-security.yml | Zizmor quét cấu hình toàn bộ workflow | Chạy thủ công |
| pipeline-io.yml | Kiểm tra input/output, SBOM runner, ký/xác minh bằng khóa lab | Chạy thủ công |
| resource-monitor.yml | Theo dõi CPU, RAM, đĩa trong tác vụ mẫu | Chạy thủ công |
| runner-check.yml | Kiểm tra runner, mạng và quét inventory package Ubuntu | Chạy thủ công |
| cis-1-1-scan.yml | Placeholder, chỉ echo; KHÔNG quét bảo mật | Chạy thủ công |

Mở **Actions → chọn workflow → Run workflow** để chạy thủ công. SBOM và chữ ký tải ở mục Artifacts của phiên chạy Pipeline Input Output; báo cáo Gitleaks được lưu ngay cả khi phát hiện secret.

## Cách đọc kết quả
- Gitleaks có thể báo FAIL vì các chuỗi credential đã tồn tại trong lịch sử repository nguồn. Đây là phát hiện bảo mật, không phải xung đột merge. Không có allowlist hoặc bỏ qua lỗi để làm xanh kiểm tra. Báo cáo Gitleaks mới dùng redaction.
- Trivy và quét runner hiện là quan sát kết quả; job xanh không chứng minh không có CVE. Xem log và phạm vi quét.
- SBOM chứa package Ubuntu của runner; chữ ký dùng khóa tạm cho thí nghiệm, chưa là quy trình ký release production.
- Workflow demo không phải bằng chứng đạt CIS.
- Settings, collaborators, branch protection, Rulesets, Secrets, CodeQL default setup và lịch sử Actions không được sao chép từ repo nguồn.

## Thay đổi chỉ trong repo tích hợp
Lần nhập đầu giữ nguyên file repo nhóm. Sau kiểm tra thực tế, bản tích hợp cố định SHA các action còn dùng tag/branch, tắt persist-credentials của checkout, bổ sung concurrency/timeouts và lưu báo cáo Gitleaks đã che secret. CODEOWNERS nguồn chỉ được lưu tham khảo, chưa kích hoạt vì chưa xác minh quyền người sở hữu mã trong repo này.

Chi tiết: [hướng dẫn tích hợp](docs/integration/README.vi.md).

## Kết quả đã chạy

Xem [bảng kết quả và liên kết từng phiên chạy](docs/integration/RESULTS.vi.md).

## Bài thực hành CIS bổ sung

- `dependency-policy.yml`, `dependency-vulnerability.yml`, `license-review.yml` và `ownership-monitor.yml` kiểm tra các gói mẫu trong `docs/integration/dependency-lab/`. Các gói mẫu không thuộc môi trường chạy của ứng dụng.
- `pipeline-io.yml` bổ sung metadata nguồn gốc và chữ ký cho `origin.json` (CIS 4.4.1). Khóa ký tạm phục vụ bài thực hành.
- `artifact-encryption.yml` chỉ mã hóa dữ liệu ngẫu nhiên của bài thực hành và lưu đầu ra mã hóa. Để chạy phần giải mã, quản trị viên cần cấu hình environment `trusted-decryption` với quy tắc bảo vệ phù hợp, đặt secret `ARTIFACT_DECRYPTION_PRIVATE_KEY_PEM` khớp với khóa công khai trong `docs/integration/artifact-lab/public.pem` (thay khóa công khai nếu dùng cặp khóa của nhóm), rồi chạy thủ công trên `main` với tùy chọn `decrypt`.
