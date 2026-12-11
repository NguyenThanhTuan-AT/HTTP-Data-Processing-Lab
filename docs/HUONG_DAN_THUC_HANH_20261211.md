# Hướng dẫn thực hành HTTP Data Processing Lab

Áp dụng cho bản local mới nhất trên nhánh `refactor/http-research`, hợp đồng DELETE 200. Tài liệu được đối chiếu với mã giao diện, API và biên bản kiểm chứng hiện có. Lần viết tài liệu này không chạy thêm request tạo/xóa dữ liệu.

**Trình tự:** chuẩn bị → Methods/CRUD trong Ứng dụng xử lý dữ liệu → Kiểm tra dữ liệu JSON → Định dạng và nén dữ liệu → Bảo mật HTTP → xuất kết quả và chụp báo cáo.

Các response minh họa dưới đây mô tả cấu trúc/kết quả theo hợp đồng, **không phải kết quả mới vừa đo**. ID `123` trong ví dụ chỉ để minh họa; thao tác thật phải dùng ID server vừa trả cho bạn. Không sao chép latency hoặc số lượng Item từ tài liệu làm kết quả của mình.

## 1. Chuẩn bị phiên thực hành

### 1.1. Mở đúng Lab

Mở **http://127.0.0.1:8001/** bằng trình duyệt. Nếu còn giao diện cũ, xuất CSV phiên cần giữ trước rồi nhấn **Ctrl+Shift+R**.

Dấu hiệu đúng bản: sidebar không có TN01 riêng; DELETE trả 200 có JSON; không có khung báo thành công/lỗi nghiệp vụ dưới form. Giao diện gồm:

| Mục | Công việc |
|---|---|
| Tổng quan | Vào ứng dụng hoặc một trong ba mục thực nghiệm |
| Ứng dụng xử lý dữ liệu | GET, POST, PUT, PATCH, DELETE, query và thử Headers/body |
| Kiểm tra dữ liệu JSON | Gửi raw JSON đúng/sai, đối chiếu Item trước/sau |
| Định dạng và nén dữ liệu | So sánh JSON/CSV, Không nén/GZip |
| Bảo mật HTTP | Danh tính fixture, quyền, rate limit, Stored XSS cô lập |
| Kết quả và nhật ký | Làm mới log, xuất kết quả CSV và log CSV |
| Cách sử dụng | Phần hướng dẫn có thể mở/thu gọn ở cuối trang |

Nếu cần tự khởi động, mở PowerShell tại dự án:

```powershell
Set-Location 'C:\Users\LENOVO\Documents\ChatGPT\Lập trình KB\HTTP-Data-Processing-Lab'
git branch --show-current
..\.venv\Scripts\python.exe -X utf8 manage.py check
..\.venv\Scripts\python.exe -u -X utf8 manage.py runserver 127.0.0.1:8001 --noreload
```

Giữ terminal mở. Dừng bằng **Ctrl+C trong đúng terminal server**; đóng tab browser không dừng server. Không dừng Python không liên quan. Nếu cổng bận, dùng cổng khác và mở đúng cổng đó; không chạy hai server cùng DB để đo đồng thời. Với `--noreload`, sửa mã cần khởi động lại server.

Nếu báo thiếu bảng, kiểm tra đang ở đúng dự án/settings và DB `research.sqlite3` rồi mới chạy `manage.py migrate --noinput`. Không migrate hoặc sửa `db.sqlite3` của Lab cũ. Không đổi nhánh khi có thay đổi chưa commit.

### 1.2. Chọn môi trường cho báo cáo

Có thể thực hành thủ công trên 8001 với dữ liệu giả riêng của mình. Nếu muốn bắt đầu từ database trống để chụp báo cáo, **nên dùng môi trường cô lập**:

```powershell
..\.venv\Scripts\python.exe -u -X utf8 scripts/run_isolated_lab.py --port 8016
```

Mở **http://127.0.0.1:8016/**. Launcher tạo DB `isolated-*.sqlite3` mới dưới `.verification` và in đường dẫn. Mọi endpoint tương đối trong tài liệu vẫn dùng được ở cổng này. Ghi cổng và tên DB vào ghi chép của lượt chạy; không trộn ảnh 8001 với số đo 8016.

Không xóa dữ liệu có sẵn chỉ để làm danh sách rỗng. DB cô lập mới là cách có danh sách trống mà không tác động DB sử dụng. Chỉ dùng dữ liệu giả; Response Body được hiển thị thật, không tự che bí mật.

### 1.3. Chuẩn bị ảnh

Tạo một thư mục cho lượt báo cáo, ví dụ `MinhChung_HTTP_Luot01`. Dùng **Win+Shift+S** chụp vùng màn hình và lưu PNG. Tên ảnh gợi ý nằm trong từng bước.

Mỗi request nên có: ảnh form (method, endpoint, headers/body) và ảnh Inspector (status, response). Nếu không vừa màn hình, dùng cặp `-form.png` / `-response.png` liên tiếp. **Chụp trước khi gửi request khác** vì Inspector chỉ giữ response đang xem. Không đổi Method sau gửi để dàn ảnh: form mới có thể không còn khớp request đã gửi.

## 2. Hiểu form và HTTP Inspector

### 2.1. Thành phần của một request

| Thành phần | Ý nghĩa và cách điền |
|---|---|
| Method | Hành động HTTP. Chọn trước khi sửa các ô khác |
| Endpoint và query | Chỉ nhập đường dẫn, ví dụ `/api/research/items/`; không nhập lại host/port |
| Headers (JSON) | Object JSON chứa các header do bạn cấu hình |
| Request body | Nội dung gửi lên. POST/PUT/PATCH gửi nguyên văn; GET/DELETE khóa ô và không gửi body |
| Gửi yêu cầu | Gửi HTTP thật; đợi xong rồi đọc response |
| Đặt lại | Nạp lại mẫu của Method đang chọn, giữ Method; không gửi request/xóa DB/log/lịch sử |

Đổi Method nạp lại endpoint/headers/body. **Chọn Method → Đặt lại nếu cần → nhập endpoint → nhập headers/body → Gửi yêu cầu.** Không nhấn Đặt lại sau khi đã soạn một ca tùy chỉnh nếu muốn giữ nội dung đó.

Mẫu PUT/PATCH/DELETE có thể dùng ID nhận được trong phiên, nhưng ID này chỉ là gợi ý: GET danh sách/query có thể đổi nó thành ID đầu tiên của mảng; các request phụ ở bài JSON cũng có thể đổi gợi ý. Luôn đối chiếu với ID mình ghi từ POST. Nếu thấy `{id}`, thay bằng số thật. Reload mất ID ghi nhớ nhưng không xóa bản ghi.

Schema Item:

| Trường | Quy tắc |
|---|---|
| `id` | Tự sinh, chỉ đọc; lấy từ response, không gửi trong body |
| `name` | Chuỗi không trống, tối đa 80 ký tự |
| `quantity` | Số nguyên 0–1000 |

PUT phải đủ name và quantity; PATCH chỉ gửi trường muốn sửa. Tối đa 200 Item giả; gặp 409 thì kiểm tra giới hạn, không tự dọn Item có sẵn của người khác.

### 2.2. Cách đọc response

Cuộn xuống **HTTP Inspector**:

1. **Request đã gửi:** kiểm tra method/path đúng với thao tác. Query có thể được che trong vùng này; xem ô Endpoint và trường query trong response để đối chiếu. Một số trường request được che khi hiển thị.
2. **Dòng số đo:** method, HTTP status thật, ms trình duyệt, bytes sau giải nén, ms server. Chỉ có status khi thực sự nhận response HTTP.
3. **Response đã nhận → Headers:** đọc `content-type`, `content-length`, `allow`, các header đo và `content-encoding` nếu có.
4. **Response body:** đọc dữ liệu hoặc lỗi Backend trả về. Không chờ banner thành công/lỗi ở form: đã bỏ banner nghiệp vụ trùng lặp.

Ô **Định dạng JSON dễ đọc** bật để thụt dòng; bỏ tích để xem nguyên văn. Chỉ thay whitespace ngoài chuỗi, không thay nội dung hoặc số lớn, không gửi thêm request và không đổi số byte đo. HTML được hiển thị như văn bản, không thực thi.

Headers trong Request là phần Lab cấu hình, không phải toàn bộ header trên đường truyền. Host, Cookie, Content-Length, Accept-Encoding và các header tự sinh do browser quản lý/không quan sát đầy đủ. Lab tự thêm `X-Lab-Request: research`.

| Status | Cách hiểu trong Lab |
|---|---|
| 200 | Đọc/cập nhật/xóa thành công hoặc danh sách rỗng hợp lệ; xem body để biết kết quả |
| 201 | Tạo Item hoặc tạo fixture lần đầu |
| 400 | Lỗi parsing/validation/query hoặc đầu vào helper |
| 401 | Thiếu/sai danh tính fixture |
| 403 | Reader thiếu quyền hoặc request bị lớp bảo vệ từ chối |
| 404 | Không có route hoặc không có bản ghi theo ID; hai trường hợp có body khác nhau |
| 405 | Method không hỗ trợ tại đường dẫn; đọc header Allow |
| 409 | Chạm giới hạn số Item |
| 415 | Content-Type không được API chấp nhận |
| 429 | Vượt ngân sách rate limit |

Lab hiện **không dùng 204 cho DELETE hoặc ID không tồn tại**. Client chặn hoặc lỗi kết nối không phải response 400/500; không có HTTP status từ server để ghi.

## 3. Thực hành GET → POST → PUT → PATCH → DELETE

Chọn **Ứng dụng xử lý dữ liệu**. Chuẩn bị dòng ghi chép: `ID bản ghi của tôi N = …`. Chỉ tạo/xóa bản ghi của chính lượt này.

### 3.1. GET danh sách

1. Chọn Method **GET**; nhấn Đặt lại nếu cần.
2. Endpoint và query:

```text
/api/research/items/
```

3. Headers có thể giữ `{"X-Lab-Note":"demo"}`. Request body bị khóa, không cần nhập.
4. Nhấn **Gửi yêu cầu** và đọc Inspector.

Dự kiến 200. Body là object có `items` (mảng bản ghi), `query` (điều kiện lọc) và `note` (X-Lab-Note nếu có). `items: []` nghĩa danh sách rỗng hợp lệ, không phải ID không tồn tại.

**Ảnh `CRUD-01-get-list`:** Method/endpoint, body khóa, status 200 và mảng items. Nếu dùng DB cô lập mới, ảnh có thể minh chứng danh sách rỗng; không xóa dữ liệu khác để ép kết quả.

### 3.2. POST tạo và lấy ID thực

1. Chọn **POST**, endpoint giữ `/api/research/items/`.
2. Headers:

```json
{"Content-Type":"application/json","X-Lab-Note":"bao-cao"}
```

3. Request body:

```json
{"name":"Bao cao HTTP luot 01","quantity":2}
```

4. Nhấn Gửi yêu cầu **một lần**.

Dự kiến 201, body gồm id/name/quantity. Ví dụ cấu trúc (ID 123 chỉ minh họa):

```json
{"id":123,"name":"Bao cao HTTP luot 01","quantity":2}
```

Ghi ID thật là **N**. POST lại cùng body tạo bản ghi khác, không cập nhật bản ghi trước. Không lấy số lượng Item làm ID, không mặc định ID bắt đầu từ 1 hoặc liên tục.

**Ảnh `CRUD-02-post`:** body tạo, status 201 và ID response. Đối chiếu đúng tên/quantity mình gửi.

### 3.3. GET theo ID vừa tạo

1. Chọn GET. Endpoint tự về danh sách, nên **nhập lại đường dẫn theo ID sau khi chọn Method**:

```text
/api/research/items/N/
```

2. Thay N bằng số thật; body vẫn khóa. Gửi.
3. Dự kiến 200, object bản ghi có cùng ID/tên và quantity 2. Khác GET danh sách, GET theo ID không bọc trong mảng items.

**Ảnh `CRUD-03-get-id`:** endpoint N và object cùng ID. Đây là bước đọc lại dữ liệu đã lưu, không chỉ nhìn response POST.

### 3.4. PUT đủ trường ghi được

1. Chọn PUT, kiểm tra/sửa endpoint về đúng `/api/research/items/N/`.
2. Giữ Headers Content-Type JSON.
3. Body:

```json
{"name":"Bao cao HTTP da sua","quantity":4}
```

4. Gửi và đọc body Backend.

Dự kiến 200, ID giữ nguyên; name/quantity đổi theo body. Không gửi id vì chỉ đọc. Sau khi chụp, có thể chọn GET, nhập lại N và gửi để đối chiếu dữ liệu lưu.

**Ảnh `CRUD-04-put` và tùy chọn `CRUD-04b-get-after-put`:** request đủ hai trường, response đúng ID và hai giá trị mới.

### 3.5. PATCH một phần

1. Chọn PATCH; kiểm tra lại endpoint N.
2. Headers JSON, body:

```json
{"quantity":7}
```

3. Gửi. Dự kiến 200, quantity 7, name vẫn `Bao cao HTTP da sua`.

**Ảnh `CRUD-05-patch`:** request chỉ một trường nhưng response đủ dữ liệu; chỉ rõ tên không bị mất. Có thể GET N sau đó để kiểm chứng lưu trữ.

Nếu muốn chụp Đặt lại: sửa body thành `{"quantity":99}` nhưng **chưa gửi**, nhấn Đặt lại. Vẫn là PATCH và mẫu về quantity 7; đây không phải thao tác đổi DB. Kiểm tra lại ID trước lần gửi tiếp.

### 3.6. GET query string

1. Chọn GET trước, rồi sửa Endpoint:

```text
/api/research/items/?q=HTTP&min_quantity=2
```

2. Gửi, giữ body khóa.

`?` bắt đầu query; `&` ngăn hai tham số. `q` tìm tên chứa chuỗi, không phân biệt hoa/thường; `min_quantity` lọc quantity lớn hơn hoặc bằng giá trị. Hai điều kiện kết hợp. Có thể có nhiều Item cùng khớp; kiểm tra N có mặt thay vì bắt buộc chỉ một hàng.

Đọc status 200, `items`, `query` và `note`. Với header `X-Lab-Note: demo`, note có thể là demo. Đây là metadata minh họa, không phải một trường lưu thêm của Item.

Để quan sát kết quả lọc rỗng, có thể đổi q thành chuỗi riêng chưa từng dùng, ví dụ `q=khong-khop-luot-01`. Chỉ kết luận rỗng khi thực tế items=[]; vẫn là 200. Không xóa toàn bộ Item.

**Ảnh `CRUD-06-query`:** giữ query nhìn thấy trong ô Endpoint và mảng/trường query của response. **Ảnh tùy chọn `CRUD-06b-empty-query`:** 200 cùng items=[].

### 3.7. DELETE với thông báo trong response

1. Đọc lại N đã ghi từ POST. Query ở bước trước có thể làm đổi ID gợi ý.
2. Chọn DELETE, **tự đối chiếu endpoint về đúng `/api/research/items/N/`**.
3. Body khóa; Headers mặc định X-Lab-Note hoặc {} đều dùng được.
4. Nhấn Gửi một lần.

Dự kiến **200 OK**, JSON Backend dạng sau; ID phải là N thật:

```json
{"message":"Đã xóa bản ghi thành công.","id":123}
```

Thông báo nằm trong **Response Body**, không có banner Frontend bên dưới form, không có câu tự dự đoán request tiếp theo. Không mong body rỗng 204 theo hướng dẫn cũ.

**Ảnh `CRUD-07-delete-200`:** endpoint N, status 200 và JSON thông báo/ID. Có thể bỏ tích JSON dễ đọc để chụp nguyên văn Backend.

### 3.8. GET lại cùng ID sau thao tác xóa

1. Chọn GET, rồi **nhập lại N**, không dùng endpoint danh sách mặc định.
2. Gửi và ghi kết quả thực tế.

Nếu N không còn tồn tại, response là **404**:

```json
{"detail":"Not found."}
```

Đây là kiểm tra có chủ đích, không đồng nghĩa ứng dụng hỏng. GET danh sách sau xóa có thể vẫn 200, kể cả rỗng, vì tài nguyên danh sách vẫn tồn tại.

**Ảnh `CRUD-08-get-missing`:** endpoint cùng N với ảnh DELETE và 404 thật. Đặt hai ảnh 07/08 cạnh nhau trong báo cáo.

### 3.9. Các ca lỗi CRUD nên chụp

Thực hiện trên ID đã tạo của mình hoặc N vừa xóa; không dùng ID có sẵn của người khác. Chọn Method trước rồi nhập lại endpoint/body.

| Ca | Request | Dự kiến theo hợp đồng | Minh chứng |
|---|---|---|---|
| PUT thiếu trường trên ID còn tồn tại | PUT N, body `{"quantity":5}` | 400 thiếu name; Item không đổi | `ERR-01-put-missing` |
| Sai kiểu trên ID còn tồn tại | PATCH N, body `{"quantity":"abc"}` | 400 lỗi số nguyên; Item không đổi | `ERR-02-type` |
| ID không tồn tại | GET/PUT/PATCH/DELETE theo N đã xóa | 404 cho từng method | `ERR-03-missing-id` hoặc một cặp ảnh tiêu biểu |
| Sai method/đường dẫn | PUT `/api/research/items/`, body đủ hai trường | 405, Allow của collection | `ERR-04-method` |
| Route chưa tồn tại trong phạm vi | GET `/api/research/not-found/` | 404 routing HTML, khác 404 bản ghi JSON | `ERR-05-route` |
| Ngoài phạm vi | GET `/api/hhhh/i` | Client chặn, không có HTTP status | `ERR-06-client` |

Lưu ý thứ tự: PUT/PATCH tìm Item trước khi parse body. Nếu ID đã mất, response có thể là 404 dù body cũng sai; muốn nghiên cứu validation hãy dùng ID còn tồn tại. Sau ca lỗi trên Item còn tồn tại, GET lại cùng ID để minh chứng không đổi.

## 4. Headers và body tự chỉnh — gửi lỗi đến server

Cảnh báo dưới ô là lời nhắc, không khóa nút gửi. Không sửa lỗi chỉ để nút Gửi chạy được. Khi Headers chuyển được thành HTTP headers, body được gửi nguyên văn tới API đích.

| Thử thay đổi | Nội dung để nhập | Cách đọc |
|---|---|---|
| Bỏ trống Headers | Xóa hết ô hoặc `{}` | GET danh sách vẫn có thể 200; POST thiếu Content-Type JSON có thể 415 vì browser tự gắn media type khác |
| Thay một giá trị hợp lệ | `{"X-Lab-Note":"thu-header"}` | GET danh sách, đọc note trong response |
| Headers sai JSON | `{"x` | Cảnh báo tại ô; bấm gửi vẫn gửi raw text tới helper |
| Giá trị header sai kiểu | `{"X-Lab-Note":3}` | Helper server trả 400, không gọi API đích |
| Media type sai | `{"Content-Type":"text/plain"}` và body `name=demo` | POST Items trả 415 Unsupported Media Type |
| Body sai JSON | Headers JSON; body `{"name":` | POST Items trả 400 JSON parse error |
| Body trống | Headers JSON, xóa hết body | POST Items trả 400 trường bắt buộc |

**Headers sai JSON không phải một bộ HTTP headers hợp lệ.** Lab gửi chuỗi raw trong field headers_raw tới **POST `/api/research/headers/validate/`**. Inspector phải ghi đúng path helper và response có `stage: "headers"`; API đích chưa chạy. Không ghi 400 helper thành lỗi parsing body của Items.

Nếu cả hai ô đều sai, xem lỗi Headers trước, rồi sửa riêng Headers thành `{"Content-Type":"application/json"}` và gửi lại body vẫn sai để thấy lỗi API. GET/DELETE vẫn không gửi body. Host, Cookie, Content-Length, Accept-Encoding không chỉnh trong ô này; chỉ hỗ trợ Content-Type, Authorization, X-Lab-Note.

**Ảnh `HEADER-01-raw-error`:** cảnh báo, request helper và response stage=headers. **Ảnh `HEADER-02-media`:** text/plain, body và 415 từ Items. Không chụp bí mật thật.

## 5. Thực nghiệm: Kiểm tra dữ liệu JSON

### 5.1. Mục tiêu và form

Chọn **Kiểm tra dữ liệu JSON**. Form gồm **Mẫu dữ liệu**, **Body gửi nguyên văn**, **Gửi JSON**, **Đặt lại**. Không dùng form CRUD để thay cho bốn ca của mục này nếu cần minh chứng chức năng đối chiếu trước/sau.

Mỗi lần bấm Gửi JSON, UI GET danh sách trước → POST raw body → GET danh sách sau. Inspector được đưa về response POST sau khi đối chiếu. Vì vậy Event có thể tăng nhiều dòng cho một lần bấm. Tránh sửa dữ liệu cùng lúc ở tab khác.

### 5.2. Làm lần lượt bốn ca

**Ca A — Hợp lệ**

1. Chọn Mẫu dữ liệu → Hợp lệ.
2. Sửa tên để nhận diện lượt của mình:

```json
{"name":"JSON bao cao luot 01","quantity":2}
```

3. Nhấn Gửi JSON. Đọc 201, ID thực và dữ liệu Backend trong Inspector.
4. Dòng đối chiếu có số Item trước/sau tăng một nếu không có thao tác đồng thời. Ghi ID này riêng là M, không nhầm N đã dùng ở CRUD.
5. Chụp `JSON-01-valid`: body, status, ID và đối chiếu Item.

**Ca B — Sai cú pháp**

1. Chọn Sai cú pháp. Mẫu đúng để thử lỗi là chuỗi bị cắt:

```text
{"name":"Mẫu JSON",
```

2. Không thêm ngoặc để sửa. Nhấn Gửi JSON.
3. Đọc 400 và detail JSON parse error. Vị trí cột/ký tự trong lỗi phụ thuộc chính xác chuỗi mình nhập.
4. Đối chiếu Item không thay đổi; chụp `JSON-02-parsing`.

**Ca C — Sai kiểu**

Chọn Sai kiểu, kiểm tra body:

```json
{"name":"Mẫu JSON","quantity":"abc"}
```

Gửi, đọc 400 với lỗi quantity, thường là `A valid integer is required.` JSON đúng cú pháp nhưng không đúng dữ liệu số nguyên. Chụp `JSON-03-type` cùng đối chiếu Item không đổi.

**Ca D — Thiếu trường**

Chọn Thiếu trường, kiểm tra body:

```json
{"name":"Mẫu JSON"}
```

Gửi, đọc 400 với lỗi quantity bắt buộc. Chụp `JSON-04-required` cùng đối chiếu Item.

### 5.3. Giải thích kết quả

Parsing là đọc cú pháp JSON; validation là kiểm tra object theo schema. Cả hai có thể 400 nhưng nội dung lỗi khác. Item không đổi khi lỗi không có nghĩa toàn bộ database không đổi: Event vẫn ghi request. Đối chiếu dựa API, có giới hạn 200 Item và giả định không có chỉnh sửa đồng thời.

Đặt lại của form này về mẫu Hợp lệ, không giữ mẫu lỗi đang chọn, không xóa M hoặc các kết quả phiên. Muốn đọc lại M: vào ứng dụng, chọn GET rồi nhập `/api/research/items/M/`. Chỉ xóa nếu đó là dữ liệu giả thuộc lượt mình và đã lưu minh chứng cần thiết.

Có thể thử thêm quantity 1001 hoặc body `[]`; ghi đầu vào và response thực tế. Không dùng chuỗi `"2"` làm ví dụ chắc chắn sai kiểu, vì serializer có thể chuyển chuỗi số; `"abc"` tái hiện ca lỗi đã xác định.

## 6. Thực nghiệm: Định dạng và nén dữ liệu

### 6.1. Cấu hình và quy tắc so sánh

Chọn **Định dạng và nén dữ liệu**. Các trường: **Số bản ghi (1–500)**, **Tên dữ liệu**, **Quantity (0–1000)**, **Định dạng**, **Nén**, nút **Đo dữ liệu**, **Đặt lại**.

Dataset được sinh từ cấu hình, không lấy từ bảng Item và không tạo 100 Item vào DB. Mỗi hàng có id, tên ghép số thứ tự, quantity. Giữ nguyên count/name/quantity trong bốn tổ hợp để so cùng dữ liệu.

### 6.2. Bộ mặc định

Để **100 / Dữ liệu giả HTTP / 3**, rồi làm:

| Lượt | Định dạng | Nén | Thao tác và ảnh |
|---|---|---|---|
| A1 | JSON | Không nén | Đo dữ liệu; `FORMAT-A1-json` thấy cấu hình, status và body JSON |
| A2 | JSON | GZip | Chỉ đổi Nén rồi đo; `FORMAT-A2-json-gzip` thấy Content-Encoding và byte nén |
| A3 | CSV | GZip | Chỉ đổi Định dạng rồi đo; `FORMAT-A3-csv-gzip` thấy text/csv và body hàng/cột |
| A4 | CSV | Không nén | Đổi Nén rồi đo; `FORMAT-A4-csv` và `FORMAT-A-summary` với đủ bốn dòng |

Sau mỗi lượt, chụp Inspector trước lượt tiếp theo. Bảng giữ nhiều lượt nhưng Inspector chỉ giữ response mới nhất. Không bấm Đặt lại giữa bốn tổ hợp nếu chưa muốn đổi cấu hình.

API do form tạo có dạng:

```text
/api/research/dataset/?count=100&name=...&quantity=3&representation=json&encoding=gzip
```

`name` được URL-encode; `representation=json|csv`, `encoding=identity|gzip`. UI chọn nén bằng query encoding, không cho tự sửa Accept-Encoding.

### 6.3. Đọc headers, body và phép đo

| Giá trị | Ý nghĩa |
|---|---|
| Content-Type | JSON: application/json; CSV: text/csv, thường kèm charset UTF-8 |
| Content-Encoding: gzip | Body server gửi đã nén. Không nén có thể không có header này |
| Content-Length, X-Lab-Encoded-Bytes | Entity/body bytes server gửi, đã nén nếu bật GZip |
| X-Lab-Uncompressed-Bytes | Bytes UTF-8 trước nén |
| Bytes trong metrics browser | Body đã được browser giải nén |
| Tiết kiệm | `(1 − entity/decoded) × 100%` |

Bật GZip nhưng body vẫn đọc được JSON/CSV là bình thường vì browser tự giải nén. Byte UTF-8 không phải số ký tự; số đo không gồm HTTP headers/TCP/TLS.

**Số tham khảo từ lượt kiểm chứng đã ghi trong biên bản, không phải số đo lượt của bạn:** JSON mặc định 5893 decoded / 573 GZip entity, CSV 3310 / 516. Tỷ lệ khoảng 90,28% và 84,41%. Các giá trị dùng để hiểu cách đọc; vẫn ghi response/headers mình thực nhận. Latency thay đổi giữa các lượt, không sao chép số cũ.

Không kết luận GZip luôn nhanh hơn từ một lượt local: chi phí nén, scheduling và overhead client ảnh hưởng latency. Dataset nhỏ có thể tiết kiệm ít hoặc nén lớn hơn trước nén. Latency browser và server khác phạm vi đo.

### 6.4. Bộ tùy chỉnh và reset

Đổi thành **17 / Tùy chỉnh / 9**, đo lại đủ bốn tổ hợp như A1–A4, đặt ảnh `FORMAT-B1` đến `FORMAT-B4`, thêm bảng `FORMAT-B-summary`. Không đổi tên/quantity giữa bốn lượt. So sánh định dạng trong cùng bộ; tách riêng ảnh/số liệu hai bộ dataset.

Đặt lại về cấu hình mặc định, không xóa bảng đo. Bảng giữ 20 phép đo gần nhất, CSV phiên giữ các dòng đã tích lũy; xuất trước reload. Form có ràng buộc số hàng 1–500, quantity 0–1000, tên 1–80; nhập ngoài khoảng có thể bị browser ngăn submit. Muốn nghiên cứu lỗi backend giới hạn, dùng form ứng dụng GET dataset với query ngoài khoảng và đọc 400 thật.

## 7. Thực nghiệm: Bảo mật HTTP

### 7.1. Chuẩn bị một lượt có giới hạn

Chọn **Bảo mật HTTP**:

1. Danh tính cho rate limit: `lab-reader` hoặc `lab-writer`.
2. Số request (1–8): dùng 8 để quan sát giới hạn; không bấm chạy liên tục.
3. Nội dung giả lưu cùng fixture: `Loi nhan bao cao luot 01` hoặc lời nhắn giả khác, tối đa 200 ký tự.
4. Nhấn **Kiểm tra bảo mật** một lần và đợi bảng/kết luận iframe; phần chờ iframe có thể tới khoảng 7 giây.

Đây là danh tính fixture công khai, không phải tài khoản/token thật. Số 8 chỉ là số request rate; bài còn gửi bốn probe, lưu fixture và tải hai iframe. Không thử website hoặc dữ liệu ngoài localhost.

**Ảnh `SEC-01-config`:** tên menu, danh tính rate, số request và lời nhắn của lượt.

### 7.2. Danh tính và quyền

Bài tự GET `/api/research/probe/` bốn ca:

| Ca | Authorization | Dự kiến |
|---|---|---|
| Thiếu danh tính | Không gửi | 401 |
| Sai danh tính | Bearer invalid | 401 |
| Reader thiếu quyền | Bearer lab-reader | 403 |
| Writer đúng quyền | Bearer lab-writer | 200 |

401 là thiếu/sai xác thực; 403 ở reader là đã nhận diện nhưng không có quyền writer. Không suy ra mọi API CRUD yêu cầu đăng nhập: fixture chỉ áp dụng endpoint thử tương ứng.

**Ảnh `SEC-02-probe`:** đủ bốn dòng Expected/Actual/Kết quả. Nếu muốn chụp body từng ca, sau khi lưu bảng bài thử hãy vào ứng dụng, chọn GET trước, nhập `/api/research/probe/`, lần lượt dùng Headers:

```json
{}
```

```json
{"Authorization":"Bearer invalid"}
```

```json
{"Authorization":"Bearer lab-reader"}
```

```json
{"Authorization":"Bearer lab-writer"}
```

Giữ GET/endpoint, chỉ thay Headers rồi Gửi. Đặt ảnh `SEC-P1` đến `SEC-P4` với status và body thật. Không nhấn Đặt lại giữa các ca nếu chưa muốn nhập lại endpoint probe. Authorization có thể bị che ở Request; dùng ô Headers chứa fixture công khai làm minh chứng điều kiện, không dùng bí mật thật.

### 7.3. Rate limiting

Bài gửi GET `/api/research/rate/` theo danh tính đã chọn. Ngân sách mới thường có 5 response 200, sau đó 429; header `Retry-After: 60`. Chạy lại sớm có thể 429 ngay đầu lượt; ghi đúng Actual và điều kiện, không sửa số liệu để giống mẫu.

Cửa sổ cache khoảng 60 giây/danh tính, không nhất thiết đổi đúng đầu phút đồng hồ. Chờ ít nhất 60 giây sau lượt trước nếu muốn bắt đầu lại với ngân sách mới. Reset form không reset bộ đếm; đổi danh tính là dùng ngân sách danh tính khác. Cache chỉ trong tiến trình, không phải rate limiter phân tán.

**Ảnh `SEC-03-rate`:** đủ các dòng Rate 1–8 cùng cấu hình. Cuộn bảng để chụp phần còn lại; không chạy lại chỉ để đổi vị trí ảnh. Muốn xem body/header 429 riêng có thể GET rate **một lần** bằng đúng Authorization vừa dùng ngay sau lượt hết ngân sách. Nếu thực tế đã 200 do hết cửa sổ, ghi đúng 200; không bấm hàng loạt để ép 429.

### 7.4. Stored XSS trong sandbox

Bài POST `/api/research/xss/store/` với fixture synthetic cố định và lời nhắn. Tạo fixture lần đầu trả **201**; cập nhật cùng fixture đã có trả **200**. Cả hai đều có thể là kết quả đúng tùy trạng thái DB.

Hai iframe đọc payload đã lưu qua:

```text
/api/research/xss/render/?mode=vulnerable
/api/research/xss/render/?mode=escaped
```

- **Trước escape:** script fixture được phép chạy và đánh dấu trong DOM giả.
- **Sau escape:** payload được hiển thị như văn bản, không thực thi script trong dữ liệu.
- Parent kiểm tra message từ đúng hai iframe và origin sandbox. PASS cần trước true / sau false.

Lời nhắn tự nhập luôn escape, không cho nhập HTML/script tùy ý. Hai iframe không có allow-same-origin; CSP chặn kết nối mạng/form. Đây là mô phỏng local với fixture cố định, không phải tắt bảo vệ browser chính.

**Ảnh `SEC-04-store`:** dòng Lưu fixture SQLite với Actual 201 hoặc 200. **Ảnh `SEC-05-xss`:** hai khung Trước/Sau và verdict PASS/FAIL. Nếu thiếu bằng chứng iframe hoặc báo FAIL, giữ nguyên kết quả và ghi lý do quan sát được; không gọi 200 HTTP là bằng chứng đã thực thi XSS.

Inspector dùng chung có thể đang hiển thị POST lưu fixture, vì iframe tải trực tiếp không cập nhật Inspector. Muốn xem CSP riêng, dùng GET render escaped trong form ứng dụng; response HTML ở Inspector chỉ là chữ, không thực thi và không thay thế ảnh iframe.

### 7.5. Đặt lại và lưu kết quả

Đặt lại form về lab-reader/8/lời nhắn mặc định, không xóa fixture, log hoặc làm mới ngân sách rate. Input của lượt đang chạy được chụp khi bấm gửi; reset input không đổi request đã bắt đầu. Chờ xong mới chụp và xuất CSV.

## 8. Kết quả, nhật ký và bộ ảnh báo cáo

### 8.1. Xuất đúng hai loại CSV

1. Chụp response còn cần trước khi gửi request mới.
2. Nhấn liên kết **Kết quả và nhật ký**, nhấn **Làm mới**, chụp `LOG-01` có các request liên quan.
3. Nhấn **Xuất kết quả CSV** → file `http-experiments.csv` (browser có thể thêm số nếu trùng tên).
4. Nhấn **Tải log CSV** → `http-events.csv`.
5. Lưu hai file cùng thư mục ảnh và ghi cổng, ngày/giờ, tên lượt, cấu hình dataset/danh tính.

CSV kết quả chứa các dòng JSON/nén/bảo mật đã tích lũy trong phiên; **CRUD thủ công không tự tạo dòng trong CSV này**. Minh chứng CRUD dùng ảnh Inspector, Event CSV hoặc script cô lập. CSV kết quả không tồn tại sau reload; Item/Event trong SQLite vẫn còn.

Log giữ tối đa 500 metadata, bảng hiện 30 dòng; không lưu query/headers/body/credentials. Đọc log không tự ghi thêm Event. Routing 404 trong namespace có log; request bị chặn ở client hoặc lớp LocalOnly trước đo không có Event. Không kết luận mọi request của một lần bấm đều là request nghiệp vụ chính, vì JSON/helper/iframe có request phụ.

### 8.2. Checklist ảnh

| Nhóm | Ảnh cần chuẩn bị | Điều kiện đọc được |
|---|---|---|
| CRUD | CRUD-01 đến CRUD-08 | Method/endpoint/body, ID thực, status và response tương ứng |
| Lỗi/Headers | ERR-01…06, HEADER-01…02 theo ca đã làm | Phân biệt 400/404/405/415 và client không có status; helper đúng path |
| JSON | JSON-01…04 | Bốn input, response và đối chiếu Item |
| Định dạng/nén | FORMAT-A1…A4 + summary; bộ B nếu làm tùy chỉnh | Cùng dataset, encoded/decoded, Content-Encoding và tỷ lệ |
| Bảo mật | SEC-01…05; SEC-P1…P4 nếu chụp body riêng | Cấu hình, 401/403/200, rate, fixture 201/200, hai iframe/verdict |
| Nhật ký/xuất | LOG-01 và hai CSV | Event liên quan, không gán tổng lịch sử cho một lượt |

Có thể gộp hai nội dung trong một ảnh khi vẫn đọc được, không cần chụp mọi ca tùy chọn. Tránh ảnh chỉ có status mà không thấy điều kiện gửi. Giữ sáng/tối, zoom và kích thước chữ thống nhất. Dùng bảng cuộn riêng khi màn hình hẹp.

### 8.3. Mẫu ghi kết quả cho chính lượt của mình

| Mã ảnh | Request/điều kiện | Dự kiến theo hợp đồng | Kết quả thật | Browser/server ms | Entity/decoded bytes | Giải thích |
|---|---|---|---|---|---|---|
| … | … | … | … | … | … | … |

Điền số đo thực tế, không sao chép số tham khảo. Ca XSS message không đo ms/bytes thì ghi không đo, không tự điền 0. Với JSON, phân biệt Item và Event. Với nén, ghi cấu hình đủ ba trường dữ liệu. Với rate, ghi ngân sách mới/còn lại nếu biết.

Khi viết mỗi mục: mục tiêu → đầu vào → dự kiến → quan sát thật → giải thích → ảnh/CSV → giới hạn. Lỗi cố ý 400/401/403/404/405/415/429 có thể là kết quả thực nghiệm đúng. Mã nghiên cứu TN có thể dùng trong báo cáo nhưng không phải tên menu hiện tại.

## 9. Lỗi thường gặp

| Hiện tượng | Cách xử lý |
|---|---|
| Không mở được Lab | Xem đúng terminal server, URL http/127.0.0.1/cổng; không dùng file HTML hay https. Không tự thay firewall/VPN |
| Không tìm thấy Python/dependency | Dùng đúng môi trường cha ../.venv đã nêu; kiểm tra môi trường trước khi cài lại |
| Gửi GET nhưng lại thấy danh sách thay vì ID | Sau đổi Method, nhập lại endpoint N; Đặt lại GET cũng trả về danh sách |
| Có cảnh báo Headers/body | Vẫn có thể gửi để xem response thật; phân biệt helper Headers với API đích |
| PUT thiếu trường | Gửi đủ name/quantity hoặc dùng PATCH nếu chỉ muốn một phần |
| DELETE không có banner | Đúng thiết kế; đọc JSON detail/id trong Response Body, status thành công là 200 |
| GET ID thiếu trả 404 | Đúng hợp đồng; không đổi thành 204. GET danh sách rỗng là trường hợp khác, vẫn 200 |
| 429 đến sớm | Ngân sách danh tính đã dùng; chờ cửa sổ, không reset form để giả định mới |
| XSS đang chờ/FAIL | Đợi kết luận, xem hai frame và dòng log; giữ đúng kết quả, không chỉ dựa status 200 |
| CSV không có CRUD | CRUD thủ công không tích lũy dòng kết quả UI; dùng ảnh/log/script |
| Reset nhưng dữ liệu còn | Chỉ reset đầu vào, không xóa DB/log/lịch sử |
| Mất bảng sau reload | Kết quả phiên browser đã mất; xuất CSV trước reload lần sau |

## 10. Kiểm chứng tự động trong môi trường cô lập

Phần này bổ sung bằng chứng, không thay thế chụp UI. Không chạy script có thao tác tạo/xóa trên DB đang sử dụng.

```powershell
..\.venv\Scripts\python.exe -X utf8 manage.py test --noinput
node scripts/test_research_ui.cjs
..\.venv\Scripts\python.exe -u -X utf8 scripts/run_isolated_lab.py --port 8016
```

Launcher in tên DB mới; terminal khác chạy script với đúng tên đó:

```powershell
..\.venv\Scripts\python.exe -X utf8 scripts/run_experiments.py --port 8016 --isolated-db .verification/isolated-TEN-THUC-TE.sqlite3 --output .verification/bao-cao-luot01.csv
```

Thay literal TEN-THUC-TE bằng tên thật vừa in. Marker server phải khớp DB thì script mới chạy. Đổi output cho từng lượt để không ghi đè minh chứng. Script tạo/xóa Item riêng, lưu fixture và tiêu thụ rate; không chạy đồng thời với lượt UI cần đối chiếu. Python kiểm tra raw GZip/storage/HTTP/CSP; XSS thực thi phải có bằng chứng browser.

[Hợp đồng API](API.md) và [biên bản kiểm chứng](VERIFICATION.md) ghi kết quả đã đo và phạm vi. Bằng chứng DELETE 204 trong tài liệu lịch sử không mô tả hợp đồng hiện tại. Kết thúc: xuất ảnh/CSV, ghi điều kiện và dừng đúng server nếu không dùng tiếp; không commit/push khi chưa có yêu cầu.

