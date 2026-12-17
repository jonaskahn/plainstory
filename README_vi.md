<p align="center">
  <img src="logo.svg" alt="Plainstory" width="96" />
</p>

<h1 align="center">Plainstory</h1>

<p align="center">
  Bộ kỹ năng phân tích nghiệp vụ cho trợ lý lập trình của bạn.<br />
  Từ ghi chú rời rạc thành tính năng, công việc, quyết định và sơ đồ rõ ràng, tất cả lưu bằng Markdown thuần.
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README_zh-CN.md">简体中文</a> ·
  <a href="README_es.md">Español</a> ·
  <a href="README_hi.md">हिन्दी</a> ·
  <a href="README_pt-BR.md">Português (BR)</a> ·
  <a href="README_ru.md">Русский</a> ·
  <a href="README_ja.md">日本語</a> ·
  <a href="README_de.md">Deutsch</a> ·
  <a href="README_fr.md">Français</a> ·
  <a href="README_ko.md">한국어</a> ·
  <a href="README_vi.md">Tiếng Việt</a>
</p>

---

> **Plainstory là bản rút gọn của [specwright](https://github.com/jonaskahn/specwright), tập trung vào phân tích nghiệp vụ.**
> specwright còn có cả vai trò lập trình viên và kiểm thử viên. Plainstory bỏ những phần đó và chỉ giữ lại công việc
> của BA: bạn định hình các tính năng, thống nhất với nhóm rồi chuyển sang công cụ quản lý công việc.

## Cài đặt

macOS và Linux:

```sh
curl -fsSL https://raw.githubusercontent.com/jonaskahn/plainstory/main/install.sh | sh
```

Windows (PowerShell):

```powershell
irm https://raw.githubusercontent.com/jonaskahn/plainstory/main/install.ps1 | iex
```

Nếu đã có Node, bạn có thể cài qua skills CLI:

```sh
npx skills add jonaskahn/plainstory -g
```

Trình cài đặt không cần Python hay Node. Nó sẽ hỏi bạn muốn cài cho trợ lý nào và mặc định cài cho tất cả dự án;
thêm `--project` (hoặc `-Project` trên Windows) nếu chỉ muốn cài cho dự án hiện tại. Chạy lại để nâng cấp.
Cách chỉ định phiên bản, nhánh và plugin Claude Code có trong [docs/install.md](docs/install.md).

**Để chạy các kỹ năng**, bạn cần Python 3.10 trở lên (chỉ dùng thư viện chuẩn). Git là tùy chọn.
Bảng điều khiển cần Node 24 trở lên, và `ps-start` sẽ đề nghị cài giúp khi bạn đồng ý với kế hoạch.

## Bốn kỹ năng

Chúng chạy theo thứ tự, và bạn có thể quay lại bước trước bất cứ lúc nào.

| Kỹ năng | Việc nó làm giúp bạn |
| --- | --- |
| `ps-start` | Tìm thư mục dự án hoặc tạo mới, nhận các cột mốc của bạn hoặc gợi ý một bộ, rồi cho bạn biết bước tiếp theo. Nói `continue` để làm tiếp từ chỗ dự án đang dừng. |
| `ps-craft` | Nhập ghi chú, tài liệu và ticket, thống nhất mục đích với bạn rồi chia thành các tính năng kèm tiêu chí chấp nhận. Tính năng đã được chấp nhận sẽ có các công việc đi kèm. Điểm còn bỏ ngỏ thành câu hỏi, lựa chọn thành quyết định, và thay đổi trên phần việc đã xong thành yêu cầu thay đổi. |
| `ps-ship` | Đăng các tính năng và công việc đã chấp nhận lên Jira, GitHub hoặc GitLab, chỉ khi bạn yêu cầu, sau một lần chạy thử và sự đồng ý mới của bạn. Khi cần, nó kéo trạng thái về. |
| `ps-view` | Mở bảng điều khiển cục bộ tại `http://127.0.0.1:4173`: Trang chủ, Tính năng với thẻ Truy vết, từng tính năng và Quyết định. Tại đây bạn có thể trả lời câu hỏi, chấp nhận tính năng và xác nhận công việc. |

Các vấn đề kỹ thuật được giải thích bằng lời dễ hiểu, kèm hướng xử lý gợi ý và lý do. Bạn là người quyết định:
đồng ý thì nó trở thành một quyết định, tạm gác thì nó vẫn là câu hỏi còn mở.

## Một phiên làm việc

Mở kho mã của bạn và nói với trợ lý lập trình:

```text
bắt đầu viết đặc tả cho luồng hoàn tiền
```

Sau đó cứ tiếp tục trò chuyện bình thường:

```text
nhập các tài liệu này
tiếp tục
chấp nhận FEAT-001
đổi FEAT-001: cho phép hoàn tiền trong 30 ngày
mở bảng điều khiển
đăng FEAT-001 lên Jira
đồng bộ trạng thái từ Jira
```

Các lệnh `/ps-start`, `/ps-craft`, `/ps-ship`, `/ps-view` và `/ps-continue` cũng làm đúng những việc đó.

## Làm việc với công cụ quản lý công việc

- **Đăng lên** luôn hiển thị bản chạy thử trước và chờ bạn đồng ý.
- **Sơ đồ** được vẽ bằng SVG. Trước khi đăng, mỗi sơ đồ có thêm một bản PNG: đính kèm trong Jira,
  hoặc liệt kê để bạn tự tải lên nơi khác.
- **Trạng thái** chỉ được kéo về khi bạn yêu cầu. Trạng thái nào của công cụ mà bộ kit không ánh xạ được sẽ được
  hỏi một lần rồi lưu trong `project.yaml`, mục `tracker.status_map`.
- **Thay đổi sau khi đăng**: mục chưa xong sẽ được cập nhật ngay tại chỗ ở lần đăng sau. Mục đã xong sẽ có một
  yêu cầu thay đổi được đề xuất, chỉ mở khi bạn đồng ý và được liên kết hai chiều với tính năng.

## Thư mục dự án

Mỗi dự án là một thư mục bình thường. Bạn đặt tên dự án; thư mục lấy tên đó viết thường, các từ nối bằng dấu `-`
(dự án tên “Refund Portal” nằm trong `refund-portal/`):

```text
<your-project>/
├── project.yaml          # tên, mã, cài đặt, nhóm, cột mốc
├── INDEX.md              # bảng công việc và các bước tiếp theo (tự sinh)
├── GUIDE.md              # cách đọc thư mục này
├── inputs/               # những gì bạn cung cấp: nguồn, tài nguyên, bản chụp
├── analysis/             # những gì đã hiểu ra: bản đồ tài liệu, ý tưởng
├── features/<group>/
│   └── FEAT-001.md       # tính năng, rồi các công việc của nó dưới ## Tasks
├── diagrams/             # FEAT-001.flow.svg và FEAT-001.flow.png
├── review/FEAT-001/      # gói rà soát và bản tóm tắt
├── questions/            # Q-001--<slug>.md
├── decisions/            # DEC-001--<slug>.md
├── changes/              # CR-001.md
└── .metadata/            # sổ đăng ký, nhật ký, dữ liệu được sinh ra
```

Cài đặt cá nhân của bạn nằm trong `~/.plainstory`. Mỗi bước kết thúc bằng một commit, và một lần push nếu đã đặt
remote. Hãy nói `giữ đặc tả ở máy cục bộ` hoặc `làm quy trình nhẹ hơn` để thay đổi điều này.

## Tài liệu

[Cài đặt](docs/install.md) · [Thuật ngữ](docs/glossary.md) · [Quy ước](docs/conventions.md) ·
[Bảo mật](docs/security.md) · [Nguồn](docs/sources.md) · [Nhật ký thay đổi](CHANGELOG.md)

## Đóng góp cho Plainstory

```sh
make lint      # kiểm tra định dạng, Ruff, kiểm tra mã nguồn và gói
make test      # kiểm thử đơn vị và thư viện kỹ năng
make console   # kiểm tra kiểu và kiểm thử bảng điều khiển (Node 24)
```

Mã dùng chung nằm trong `skills/_shared/` và `make format` sao chép nó vào từng kỹ năng.

## Giấy phép

MIT. Xem [LICENSE](LICENSE) và [NOTICE](NOTICE).
