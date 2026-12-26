<p align="center">
  <img src="logo.svg" alt="Plainstory" width="96" />
</p>

<h1 align="center">Plainstory</h1>

<p align="center">
  Biến những ghi chú rời rạc thành tính năng mà nhóm của bạn xây dựng được, thống nhất với bạn trước.<br />
  Phân tích nghiệp vụ cho trợ lý lập trình hoặc ứng dụng chat AI của bạn, lưu bằng Markdown thuần.
</p>

<p align="center">
  <a href="#tình-huống-sử-dụng">Tình huống sử dụng</a> ·
  <a href="#bắt-đầu">Bắt đầu</a> ·
  <a href="#năm-kỹ-năng">Kỹ năng</a> ·
  <a href="#thư-mục-dự-án">Thư mục dự án</a> ·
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
  <img src="docs/diagrams/plainstory-banner.svg" alt="Khi nào: một ý tưởng cần thành tính năng, một thay đổi cần được ghi lại và truy vết, hoặc nhóm làm việc trên Jira, GitHub hay GitLab. Vì sao: mọi quyết định nằm trong tệp, không gì được xây trên một câu hỏi còn mở, và bạn duyệt đúng câu chữ sẽ được giao. Cách làm: chia sẻ ghi chú, Discover, thống nhất mục đích, viết và rà soát, duyệt câu chữ, bàn giao công việc." width="100%" />
</p>

Bạn nói; Plainstory lắng nghe, hỏi đúng câu cần hỏi và ghi lại tất cả. Bạn vẫn là người quyết định: không gì có hiệu lực cho đến khi bạn duyệt đúng câu chữ.

## Tình huống sử dụng

<p align="center">
  <img src="docs/diagrams/plainstory-use-cases.svg" alt="Bốn cách bắt đầu. Định hình ý tưởng mới: nói bắt đầu đặc tả cho hoàn tiền. Hiểu một đống tài liệu: nói nhập thư mục này. Thay đổi điều đã thống nhất: nói đổi FEAT-004: hoàn tiền trong 30 ngày. Giao việc cho nhóm: nói đăng FEAT-004 lên Jira." width="100%" />
</p>

### Định hình một ý tưởng mới

Bạn có một ý tưởng sơ khai và một hạn chót. Hãy nói `bắt đầu viết đặc tả cho luồng hoàn tiền`. Plainstory hỏi về mục đích, những người liên quan và những gì còn chưa rõ, mỗi lần vài câu, câu nào cũng kèm một gợi ý trả lời. Bạn thống nhất mục đích và cách chia thành các cột mốc; nó viết từng tính năng kèm tiêu chí chấp nhận và cho rà soát trước khi đến tay bạn.

**Bạn nhận được** các tính năng mà nhóm xây dựng được mà không phải đoán, và công việc truy về từng tiêu chí.

### Hiểu một đống tài liệu

Đặc tả, ticket, email và mockup nằm rải rác khắp các thư mục. Hãy nói `nhập thư mục này`. Plainstory đọc chúng theo từng đợt, quét thông tin bí mật và dựng một bản đồ về nội dung của chúng: chỗ nào khớp, chỗ nào mâu thuẫn. Một mâu thuẫn trở thành câu hỏi cho bạn, không bao giờ bị chọn ngầm.

**Bạn nhận được** một bức tranh về toàn bộ tài liệu, và mọi nhận định trong tính năng đều dẫn nguồn.

### Thay đổi điều đã thống nhất

Thời hạn hoàn tiền đổi từ 14 lên 30 ngày. Hãy nói `đổi FEAT-004: cho phép hoàn tiền trong 30 ngày`. Plainstory xem tính năng đang ở đâu. Chưa xong thì sửa trực tiếp; đã xong thì đề xuất một yêu cầu thay đổi và chỉ mở khi bạn đồng ý. Một thay đổi đi đến mọi tính năng nó chạm tới, và bạn chỉ duyệt một lần.

**Bạn nhận được** một bản ghi rõ ràng về điều gì đã đổi, vì sao, và khi nào bạn duyệt.

### Giao việc cho nhóm

Nhóm của bạn làm việc trên Jira, GitHub hoặc GitLab. Hãy nói `đăng FEAT-004 lên Jira`. Plainstory cho xem bản chạy thử trước và không ghi gì cho đến khi bạn đồng ý lần nữa. Sau đó, `đồng bộ trạng thái từ Jira` kéo trạng thái về.

**Bạn nhận được** các mục trên công cụ quản lý công việc, viết từ câu chữ đã duyệt và liên kết với tính năng.

### Xem bằng hình

Một luồng dễ thống nhất hơn khi mọi người nhìn thấy nó. Hãy nói `vẽ FEAT-004` hoặc `vẽ sơ đồ nhóm hoàn tiền`. Plainstory vẽ từ câu chữ đã thống nhất, theo phong cách bạn chọn, rồi hỏi có giữ lại không và giữ ở đâu.

**Bạn nhận được** mỗi hình bạn giữ lại ở dạng SVG gọn gàng và PNG, sẵn sàng cho trang tài liệu, slide hay ticket.

### Rà soát và duyệt trên trình duyệt

Hãy nói `mở bảng điều khiển`. Một trang cục bộ cho thấy mọi tính năng, phần truy vết và các quyết định còn mở. Bạn có thể trả lời câu hỏi, chấp nhận tính năng và xác nhận công việc ngay tại đó; không gì rời khỏi máy của bạn.

## Bắt đầu

Plainstory có hai phiên bản. Cả hai theo cùng quy tắc và ghi ra cùng loại tệp.

|  | Core | Full |
| --- | --- | --- |
| **Dùng ở đâu** | trong chat: Claude, ChatGPT hoặc Gemini | trong trợ lý lập trình: Claude Code, Codex, Cursor và các trợ lý khác |
| **Là gì** | một kỹ năng nhỏ trong tệp ZIP bạn tải lên | năm kỹ năng, cài bằng một lệnh |
| **Làm được gì** | đọc tài liệu, hỏi, chia nhỏ, viết, rà soát, lập công việc, xử lý thay đổi, giải thích, vẽ hình | như trên, thêm Jira, GitHub và GitLab, bảng điều khiển, lịch sử Git, bộ tài liệu lớn, rà soát sâu hơn và 20 loại hình vẽ |
| **Dự án của bạn** | một tệp ZIP bạn tải về và đính kèm lại lần sau | một thư mục cạnh tài liệu của bạn |

Chưa chắc chọn gì? Hãy bắt đầu với core. Full mở được ngay tệp ZIP của core, nên bạn không mất gì khi chuyển sang.

### Core: trong chat

1. Tải `plainstory-core-<version>.zip` từ [bản phát hành mới nhất](https://github.com/jonaskahn/plainstory/releases/latest). Đừng giải nén.
2. Thêm tệp đó trong phần cài đặt kỹ năng (skills) của ứng dụng.
3. Đính kèm ghi chú hoặc mô tả ý tưởng, rồi nói `dùng plainstory: bắt đầu viết đặc tả cho luồng hoàn tiền`.

Bạn nhận được dự án dưới dạng tệp ZIP, và mỗi hình vẽ ở cả SVG lẫn PNG. Ở cuộc chat mới, đính kèm lại tệp ZIP đó và nói `tiếp tục`.

### Full: với trợ lý lập trình

macOS và Linux:

```sh
curl -fsSL https://raw.githubusercontent.com/jonaskahn/plainstory/main/install.sh | sh
```

Windows (PowerShell):

```powershell
irm https://raw.githubusercontent.com/jonaskahn/plainstory/main/install.ps1 | iex
```

Có Node, dùng skills CLI:

```sh
npx skills add jonaskahn/plainstory -g
```

Trình cài đặt không cần Python hay Node, và hỏi cài cho trợ lý nào (Claude Code, Codex, Cursor và các trợ lý khác nó tìm thấy). Chạy lại để nâng cấp. Các kỹ năng cần Python 3.10 trở lên; bảng điều khiển cần thêm Node 24, và `ps-start` sẽ đề nghị cài khi bạn đồng ý. Phiên bản, nhánh và plugin: [docs/install.md](docs/install.md).

Sau đó mở trợ lý lập trình trong thư mục chứa tài liệu của bạn và nói:

```text
bắt đầu viết đặc tả cho luồng hoàn tiền
```

`tiếp tục` luôn làm tiếp từ chỗ dự án đang dừng. Các lệnh `/ps-start`, `/ps-craft`, `/ps-ship`, `/ps-view`, `/ps-explain` và `/ps-continue` cũng làm như vậy.

## Năm kỹ năng

| Kỹ năng | Làm gì cho bạn |
| --- | --- |
| `ps-start` | Tìm hoặc tạo thư mục dự án, dùng các cột mốc của bạn hoặc gợi ý một bộ, và chuyển mỗi yêu cầu đến kỹ năng phụ trách. |
| `ps-craft` | Nhập tài liệu, chạy Discover, chia phạm vi, viết và rà soát tính năng, viết công việc, ghi lại câu hỏi, quyết định và thay đổi, và vẽ hình. |
| `ps-ship` | Đăng tính năng và công việc đã duyệt lên Jira, GitHub hoặc GitLab, chỉ khi bạn yêu cầu, sau bản chạy thử và cái gật đầu của bạn. |
| `ps-view` | Mở bảng điều khiển cục bộ: Trang chủ, Tính năng với thẻ Truy vết, từng tính năng, và Quyết định. |
| `ps-explain` | Trả lời câu hỏi là gì, vì sao hoặc nếu như về một mục: đang ở đâu, làm gì tiếp theo, thay đổi sẽ ảnh hưởng đến những gì. Không sửa gì cả. |

Một vấn đề kỹ thuật được giải thích bằng lời dễ hiểu, kèm cách làm gợi ý. Đồng ý thì nó thành một quyết định; tạm gác thì nó vẫn là câu hỏi mở.

## Thư mục dự án

```text
refund-portal/
├── project.yaml          # tên, mã, cài đặt, nhóm, cột mốc
├── INDEX.md              # bảng công việc và bước tiếp theo (tự sinh)
├── inputs/               # những gì bạn đưa vào: nguồn, tài sản, bản chụp
├── analysis/             # những gì đã hiểu: bản đồ tài liệu, bản tóm tắt ý tưởng
├── features/<group>/
│   └── FEAT-001.md       # tính năng, rồi công việc dưới ## Tasks
├── diagrams/             # FEAT-001.flow.svg và .png, kèm dữ liệu gốc của hình
├── review/FEAT-001/      # gói rà soát và bản tóm tắt
├── questions/  decisions/  changes/
└── .metadata/            # sổ đăng ký, nhật ký, dữ liệu tự sinh
```

Thư mục nằm cạnh tài liệu của bạn, không bao giờ nằm trong kho mã nguồn. Có Git thì mỗi bước đều được commit, và được đẩy lên khi có remote.

## Thiết lập

| Thiết lập | Mặc định | Hãy nói |
| --- | --- | --- |
| Độ sâu rà soát | `light`: một người phản biện | `làm quy trình đầy đủ` |
| Luồng làm việc | `auto`: chạy tiếp đến khi bạn cần quyết định | `hỏi tôi trước mỗi bước` |
| Phê duyệt | `optional`: bạn duyệt là đủ | `yêu cầu phê duyệt chính thức` |
| Lịch sử đặc tả | `shared`: commit và đẩy lên | `giữ đặc tả ở máy` |
| Kiểu sơ đồ | Field | `cho tôi xem các kiểu vẽ` |

## Tài liệu

[Cài đặt](docs/install.md) · [Thuật ngữ](docs/glossary.md) · [Quy ước](docs/conventions.md) ·
[Bảo mật](docs/security.md) · [Nguồn](docs/sources.md) · [Phát triển](docs/develop.md) ·
[Bảo trì](docs/maintaining.md) · [Nhật ký thay đổi](CHANGELOG.md)

## Giấy phép

MIT. Xem [LICENSE](LICENSE) và [NOTICE](NOTICE).
