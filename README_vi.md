<p align="center">
  <img src="logo.svg" alt="Plainstory" width="96" />
</p>

<h1 align="center">Plainstory</h1>

<p align="center">
  Bộ kỹ năng phân tích nghiệp vụ cho trợ lý lập trình của bạn.<br />
  Từ ghi chú rời rạc thành các tính năng mà nhóm có thể xây dựng, được thống nhất với bạn trước, lưu bằng Markdown thuần.
</p>

<p align="center">
  <a href="#vì-sao">Vì sao</a> ·
  <a href="#khi-nào-nên-dùng">Khi nào</a> ·
  <a href="#chạy-ở-đâu">Ở đâu</a> ·
  <a href="#cách-dùng">Cách dùng</a> ·
  <a href="#bốn-kỹ-năng">Kỹ năng</a> ·
  <a href="docs/install.md">Tài liệu</a>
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

<p align="center">
  <img src="docs/diagrams/traditional-vs-plainstory.svg" alt="Cách thường làm: một ý tưởng, họp và chat, một ticket, người làm tự đoán, khâu rà soát phát hiện chỗ thiếu, làm lại, rồi lặp lại. Với Plainstory: ghi chú, Discover, mục đích được thống nhất, tính năng kèm tiêu chí, bạn chấp nhận, công việc, công cụ quản lý công việc hoặc Markdown." width="100%" />
</p>

## Demo

https://github.com/user-attachments/assets/88707ef3-d205-4041-a97b-2bf1fd80fccc

Bản demo được quay bằng [Specwright](https://github.com/jonaskahn/specwright), bộ kit lớn hơn mà Plainstory được
rút gọn từ đó. Plainstory giữ phần phân tích nghiệp vụ và bỏ vai trò lập trình viên và kiểm thử viên.

## Vì sao

- **Những gì đã thống nhất bị thất lạc.** Chúng nằm trong các cuộc họp và đoạn chat, còn ticket chỉ giữ bản tóm
  tắt. Plainstory ghi mọi câu trả lời, quyết định và câu hỏi còn mở vào một tệp.
- **Người xây dựng phải tự đoán chỗ trống.** Ở đây, một tính năng có tiêu chí chấp nhận, quy tắc kèm ví dụ và
  không còn câu hỏi nghiệp vụ nào bỏ ngỏ trước khi có người bắt tay xây dựng.
- **Không ai biết điều gì đã được chấp nhận.** Bạn chấp nhận đúng nguyên văn. Chỉnh sửa về sau hiện ra như một
  thay đổi, và mọi công việc đều truy ngược được về một tiêu chí.

## Khi nào nên dùng

- Bạn có ý tưởng, ghi chú, tài liệu, ticket hoặc bản mockup, và cần các tính năng mà nhóm có thể xây dựng.
- Sản phẩm cần thay đổi, và bạn muốn thay đổi đó được viết ra, rà soát và truy vết, không bị chìm trong một luồng
  trao đổi.
- Nhóm của bạn làm việc trên Jira, GitHub hoặc GitLab và muốn có sẵn các mục được viết cho đó.
- Bạn muốn có hình vẽ về một luồng, một nhóm tính năng hoặc một kế hoạch, vẽ từ những gì đã thống nhất.

Không dành cho một bản sửa một dòng, cũng không để viết code: Plainstory dừng ở các công việc đã xác nhận.

## Chạy ở đâu

- **Trong trợ lý lập trình của bạn** (Claude Code, Codex, Cursor và các trợ lý khác mà trình cài đặt tìm thấy),
  dưới dạng bốn kỹ năng mà bạn trò chuyện bằng lời bình thường.
- **Trong một thư mục dự án** bằng Markdown thuần, đặt cạnh tài liệu của bạn, không bao giờ nằm trong kho mã.
  Có Git thì mỗi bước đều được commit.
- **Trên máy của bạn.** Bảng điều khiển mở tại `http://127.0.0.1:4173`, và không có gì được gửi đi đâu trừ khi
  bạn đăng lên công cụ quản lý công việc.

## Cách dùng

### Cài đặt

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

Trình cài đặt không cần Python hay Node, và sẽ hỏi bạn muốn cài cho trợ lý nào. Chạy lại để nâng cấp. Các kỹ
năng cần Python 3.10 trở lên; bảng điều khiển cần thêm Node 24, và `ps-start` sẽ đề nghị cài giúp khi bạn đồng ý.
Phiên bản, nhánh và plugin: [docs/install.md](docs/install.md).

### Phiên làm việc đầu tiên

```text
bắt đầu viết đặc tả cho luồng hoàn tiền
```

`ps-start` tạo thư mục dự án và hỏi bạn đang có những tài liệu gì. Sau đó `ps-craft` cùng bạn trao đổi kỹ về ý
tưởng: mục đích, những người liên quan và các câu hỏi còn mở, mỗi lần vài câu, câu nào cũng kèm một câu trả lời
gợi ý. Bạn thống nhất mục đích trước, rồi đến cách chia thành tính năng và cột mốc. Mỗi tính năng được viết ra,
được một người rà soát độc lập kiểm tra và được bạn chấp nhận; sau đó đến các công việc của nó.

### Câu nói hằng ngày

| Bạn nói | Điều gì xảy ra |
| --- | --- |
| `tiếp tục` | Làm tiếp từ chỗ dự án đang dừng và chạy cho đến khi cần bạn quyết định. |
| `nhập các tài liệu này` | Đọc tài liệu theo từng đợt và lập một bản đồ về chúng. |
| `chấp nhận FEAT-001` | Chấp nhận đúng nguyên văn bạn đã rà soát; tiếp theo là xác nhận các công việc của nó. |
| `đổi FEAT-001: cho phép hoàn tiền trong 30 ngày` | Sửa ngay tại chỗ, hoặc đề xuất một yêu cầu thay đổi nếu nó đã xong. |
| `vẽ FEAT-001`, `vẽ sơ đồ nhóm hoàn tiền` | Vẽ một hình về nó; bạn chọn có giữ lại không và giữ ở đâu. |
| `m1 có gì` | Cho xem các tính năng của cột mốc và tình trạng của từng tính năng. |
| `mở bảng điều khiển` | Mở bảng điều khiển cục bộ: trả lời câu hỏi, chấp nhận, xác nhận công việc. |
| `đăng FEAT-001 lên Jira` | Cho xem bản chạy thử, rồi chỉ đăng khi bạn đồng ý lần nữa. |
| `đồng bộ trạng thái từ Jira` | Kéo trạng thái về, chỉ khi bạn yêu cầu. |

Các lệnh `/ps-start`, `/ps-craft`, `/ps-ship`, `/ps-view` và `/ps-continue` cũng làm đúng những việc đó.
Một vấn đề kỹ thuật được giải thích bằng lời dễ hiểu, kèm hướng xử lý gợi ý: đồng ý thì nó trở thành một quyết
định, tạm gác thì nó vẫn là câu hỏi còn mở.

## Bốn kỹ năng

| Kỹ năng | Việc nó làm giúp bạn |
| --- | --- |
| `ps-start` | Tìm thư mục dự án hoặc tạo mới, nhận các cột mốc của bạn hoặc gợi ý một bộ, và chuyển mọi yêu cầu đến đúng kỹ năng phụ trách. |
| `ps-craft` | Nhập tài liệu, chạy Discover, chia phạm vi, viết và rà soát tính năng, viết công việc cho chúng, ghi lại câu hỏi, quyết định và thay đổi, và vẽ hình. |
| `ps-ship` | Đăng các tính năng và công việc đã chấp nhận lên Jira, GitHub hoặc GitLab, chỉ khi bạn yêu cầu, sau một lần chạy thử và sự đồng ý của bạn. Khi được yêu cầu, nó kéo trạng thái về. |
| `ps-view` | Mở bảng điều khiển cục bộ: Trang chủ, Tính năng với thẻ Truy vết, từng tính năng và Quyết định. |

## Thư mục dự án

```text
refund-portal/
├── project.yaml          # tên, mã, cài đặt, nhóm, cột mốc
├── INDEX.md              # bảng công việc và các bước tiếp theo (tự sinh)
├── inputs/               # những gì bạn cung cấp: nguồn, tài nguyên, bản chụp
├── analysis/             # những gì đã hiểu ra: bản đồ tài liệu, tóm tắt ý tưởng
├── features/<group>/
│   └── FEAT-001.md       # tính năng, rồi các công việc của nó dưới ## Tasks
├── diagrams/             # FEAT-001.flow.svg, và bản PNG cho công cụ quản lý công việc
├── review/FEAT-001/      # gói rà soát và bản tóm tắt
├── questions/  decisions/  changes/
└── .metadata/            # sổ đăng ký, nhật ký, dữ liệu được sinh ra
```

Mỗi bước kết thúc bằng một commit, và một lần push nếu đã đặt remote.

## Thiết lập

| Thiết lập | Mặc định | Hãy nói |
| --- | --- | --- |
| Độ sâu rà soát | `light`: một người rà soát phản biện | `chạy quy trình đầy đủ` |
| Luồng chạy | `auto`: chạy tiếp cho đến khi bạn quyết định | `hỏi tôi trước mỗi bước` |
| Phê duyệt chính thức | `optional`: bạn chấp nhận là đủ | `bắt buộc phê duyệt chính thức` |
| Lịch sử đặc tả | `shared`: commit và push | `giữ đặc tả ở máy cục bộ` |
| Kiểu sơ đồ | Field | `cho tôi xem các kiểu vẽ` |

## Tài liệu

[Cài đặt](docs/install.md) · [Thuật ngữ](docs/glossary.md) · [Quy ước](docs/conventions.md) ·
[Bảo mật](docs/security.md) · [Nguồn](docs/sources.md) · [Phát triển](docs/develop.md) ·
[Nhật ký thay đổi](CHANGELOG.md)

## Giấy phép

MIT. Xem [LICENSE](LICENSE) và [NOTICE](NOTICE).
