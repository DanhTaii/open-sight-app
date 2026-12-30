# OCR DLA, TD và TR

README này mô tả dịch vụ FastAPI của OpenSight và cách kết nối với mobile.

## Chạy backend

Chạy trong PowerShell từ thư mục gốc dự án. Nếu đã có `.venv`, có thể bỏ qua bước tạo môi trường.

```powershell
cd backend/ai-services
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Nếu có cấu hình và trọng số VietOCR trong dự án, đặt đường dẫn trước khi chạy. Hai tệp phải tương thích với nhau.

```powershell
$env:VIETOCR_CONFIG_PATH = "models_weight/ocr/viet_ocr/config.yml"
$env:VIETOCR_WEIGHTS = "models_weight/ocr/viet_ocr/weights/mcocr_vietocr.pth"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Mở `http://127.0.0.1:8000/docs` để xem API. Với điện thoại, dùng IP LAN của máy chạy backend trong biến `EXPO_PUBLIC_AI_API_URL` của mobile. Xem [README mobile](../../mobile/README.md).

## Luồng OCR hiện tại

1. **DLA** phát hiện các khối bố cục bằng `PP-DocLayoutV2` theo mặc định.
2. **TD** phát hiện vùng chữ trên toàn trang một lần, mặc định dùng `PP-OCRv5_mobile_det`.
3. **TR** cắt vùng chữ và nhận diện bằng VietOCR theo lô.
4. Hệ thống ghép dòng vào khối theo vị trí, giữ dòng không thuộc khối trong các mục riêng và tạo `full_text`.

Tọa độ `bbox` có dạng `[x_min, y_min, x_max, y_max]` theo pixel của ảnh sau khi áp dụng hướng EXIF. Thứ tự ghép dựa trên bố cục và vị trí; nên kiểm tra thêm với tài liệu nhiều cột.

## API và JSON

| Endpoint | Dữ liệu gửi | Kết quả |
| --- | --- | --- |
| `POST /ocr` | Multipart, trường `file` | JSON đầy đủ và in ra console backend sau khi xử lý thành công |
| `POST /ocr/text` | Multipart, trường `file` | Chỉ `full_text`, bỏ tính điểm nhận diện |
| `POST /analyze` | Multipart, trường `file`, tùy chọn `mode` | Luồng cũ có phân loại và tóm tắt theo chế độ |

Mobile gọi `/ocr`, nhận đủ JSON và chỉ lấy `full_text` để hiển thị và đọc. JSON đầy đủ được in ở console chạy backend, bao gồm cửa sổ Run của PyCharm nếu chạy ở đó.

Ví dụ cấu trúc phản hồi `/ocr` với dữ liệu minh họa

```json
{
  "image": {"filename": "uploaded_image.png", "width": 773, "height": 217},
  "metrics": {
    "1_layout_confidence": 0.91,
    "2_text_detection_confidence": 0.75,
    "3_text_recognition_confidence": 0.77,
    "5_summary_model_confidence": null,
    "5_summary_grounding_score": null,
    "total_detected_lines": 1
  },
  "doc_type": null,
  "summary_mode": null,
  "speech_summary": null,
  "full_text": "Văn bản nhận diện",
  "layout": [
    {"id": 0, "type": "text", "bbox": [8, 15, 769, 93], "score": 0.91, "order": 0, "text": "Văn bản nhận diện"}
  ]
}
```

Các điểm là giá trị do mô hình dự đoán, không bảo đảm nội dung chính xác. Dòng không thuộc khối DLA có `score` bằng `null`. Luồng `/ocr` hiện chỉ thực hiện DLA, TD, TR và ghép kết quả. Phân loại, sửa văn bản và tóm tắt chưa được chạy trong luồng này nên các trường tương ứng là `null`.

## Trọng số và cấu hình riêng cho OCR

- `OCR_RAW_LAYOUT_MODEL` chọn mô hình DLA cho `/ocr`, mặc định `PP-DocLayoutV2`.
- `OCR_RAW_LAYOUT_MODEL_DIR` trỏ tới thư mục trọng số DLA cục bộ. Nếu chưa có mô hình, lần chạy đầu có thể cần tải trọng số.
- Các biến TD, VietOCR và số luồng CPU được mô tả trong bảng bên dưới. Trọng số mô hình thường không được lưu trong Git.
- Các biến `OCR_LAYOUT_MODEL`, `OCR_LAYOUT_POLICY` và `OCR_DET_STRATEGY` điều khiển luồng cũ. `/ocr` luôn chạy DLA và TD toàn trang.

## Kiểm tra

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Các kiểm tra API có thể dùng mô phỏng pipeline. Để xác nhận mô hình hoạt động, gửi ảnh thật tới `/ocr` qua `/docs` và kiểm tra cả JSON lẫn console. Lần đầu có thể chậm do tải và khởi tạo mô hình.

`POST /ocr` nhận ảnh trong trường multipart `file` và trả JSON OCR thô. Luồng này chạy DLA, phát hiện chữ trên toàn trang, nhận diện VietOCR theo lô, rồi ghép dòng vào các khối theo thứ tự đọc. Dòng ngoài khối được giữ trong các mục `text` riêng.

Frontend gọi `POST /ocr` và nhận toàn bộ JSON. Backend in JSON có thụt dòng ra console khi xử lý xong. Mobile chỉ dùng `full_text` để hiển thị và đọc. `POST /ocr/text` vẫn trả riêng `full_text` cho các client cần phản hồi gọn.

Luồng `/ocr` dùng `PP-DocLayoutV2` theo notebook. Có thể đổi bằng `OCR_RAW_LAYOUT_MODEL` và trỏ đến thư mục trọng số qua `OCR_RAW_LAYOUT_MODEL_DIR`. TD và VietOCR dùng cấu hình hiện có của dịch vụ. Lần đầu có thể cần tải trọng số V2.

JSON gồm `image`, `metrics`, `doc_type`, `summary_mode`, `speech_summary`, `full_text` và `layout`. Các trường phân loại, tóm tắt và điểm tóm tắt là `null` vì luồng này chưa chạy các bước đó. Điểm TR là trung bình xác suất ký tự do VietOCR dự đoán. Điểm này không bảo đảm văn bản đúng.

`/analyze` giữ luồng cũ cho ứng dụng hiện tại. Dùng `/ocr` khi cần kết quả DLA, TD và TR theo cấu trúc trên.

# Tối ưu và đo tốc độ OCR

Chạy các lệnh từ thư mục `backend/ai-services`. Pipeline mặc định phát hiện chữ một lần trên trang, sau đó VietOCR nhận diện theo lô. Với văn bản dài một cột, chế độ tự động có thể bỏ qua mô hình bố cục. Bảng, hóa đơn và trường hợp chưa rõ vẫn chạy bố cục để ghép dòng theo khối.

## Đo trên ảnh thực tế

```powershell
cd backend/ai-services
$env:PYTHONUTF8 = "1"
.\.venv\Scripts\python.exe -m scripts.benchmark_ocr shared/sample-test/dla-sample-3.png --warmup 1 --runs 3
```

Lần warmup có thể bao gồm tải và khởi tạo mô hình. Kết quả `median_ms` là trung vị của các lần sau. API `/analyze` cũng trả `metrics.timings_ms` gồm thời gian chuẩn bị, bố cục, phát hiện chữ, nhận diện, hậu xử lý, chờ và tổng thời gian xử lý. Lần đầu có thể bao gồm khởi tạo mô hình trong thời gian của bước tương ứng.

Thêm `--compare-decoders` để đối chiếu văn bản và thời gian của bộ giải mã VietOCR nhanh và bộ giải mã gốc trên cùng ảnh.

Để so sánh đường xử lý gần với cách cũ, mở PowerShell ở cùng thư mục và chạy

```powershell
$env:OCR_DET_MODEL = "PP-OCRv5_server_det"
$env:OCR_LAYOUT_MODEL = "PP-DocLayout_plus-L"
$env:OCR_DET_STRATEGY = "layout"
$env:OCR_LAYOUT_POLICY = "always"
$env:OCR_REC_BATCH_SIZE = "1"
$env:OCR_PADDLE_MKLDNN = "0"
.\.venv\Scripts\python.exe -m scripts.benchmark_ocr shared/sample-test/dla-sample-3.png --warmup 1 --runs 3
```

Mở terminal mới để thử mặc định. Dùng cùng ảnh, cùng trọng số VietOCR và cùng thiết bị khi so sánh. Kiểm tra cả văn bản nhận được, đặc biệt chữ nhỏ, bảng nhiều cột và hóa đơn. Mô hình mobile và việc giới hạn kích thước ảnh có thể bỏ sót chữ.

## Cấu hình

| Biến | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `OCR_DET_MODEL` | `PP-OCRv5_mobile_det` | Chọn mô hình phát hiện chữ. Lần đầu có thể tải trọng số. |
| `OCR_DET_MODEL_DIR` | tự tìm trong `models_weight/paddle/` | Thư mục mô hình Paddle cục bộ. Trọng số tải về được bỏ qua bởi Git. |
| `OCR_LAYOUT_MODEL` | `PP-DocLayout-M` | Mô hình bố cục nhẹ hơn. Đặt `PP-DocLayout_plus-L` để dùng mô hình cũ. |
| `OCR_LAYOUT_MODEL_DIR` | tự tìm trong `models_weight/paddle/` | Thư mục mô hình bố cục cục bộ. |
| `OCR_DET_MAX_SIDE` | `1280` | Giới hạn cạnh dài khi phát hiện. Có thể thử 960 hoặc tăng khi chữ nhỏ. |
| `OCR_DET_STRATEGY` | `page` | `page` phát hiện một lần trên trang, `layout` chạy theo từng khối. |
| `OCR_LAYOUT_POLICY` | `auto` | `auto` có thể bỏ bố cục với văn bản một cột, `always` luôn dùng, `never` bỏ hoàn toàn. |
| `OCR_REC_BATCH_SIZE` | `8` | Số dòng tối đa mỗi lô VietOCR. Giảm nếu thiếu RAM/VRAM. |
| `OCR_CPU_THREADS` | tối đa `4` | Số luồng CPU cho Paddle và PyTorch. Thử 1, 2, 4 trên máy chạy thật. |
| `OCR_WARMUP` | `0` | Đặt 1 để nạp và chạy thử mô hình của luồng cũ khi khởi động API. Bố cục V2 của `/ocr` vẫn được nạp khi dùng lần đầu. |
| `OCR_PADDLE_MKLDNN` | `0` | Thử 1 để bật MKL-DNN trên CPU nếu phiên bản Paddle tương thích. |
| `OCR_PADDLE_DEVICE` | `cpu` | Có thể dùng `gpu:0` khi đã cài Paddle hỗ trợ GPU phù hợp. |
| `VIETOCR_DEVICE` | `auto` | Chọn CUDA nếu PyTorch hỗ trợ, hoặc đặt `cpu`. |
| `VIETOCR_DECODE` | `fast` | Giải mã greedy chỉ lấy logit lớn nhất. Đặt `stock` để dùng bộ giải mã gốc. |
| `VIETOCR_CONFIG_PATH` | trống | File YAML cấu hình VietOCR cục bộ, tránh tải cấu hình qua mạng. |
| `VIETOCR_WEIGHTS` | trống | Đường dẫn trọng số tương thích với cấu hình đã chọn. |

Chế độ tự bỏ bố cục dựa trên độ dài và vị trí dòng, vì vậy bảng một cột có thể bị nhầm thành văn bản. Đặt `OCR_LAYOUT_POLICY=always` nếu cần ưu tiên bố cục. Khi dùng `never`, hệ thống không có nhãn bảng từ mô hình bố cục. Các mô hình dùng chung được chạy tuần tự giữa các yêu cầu trong một tiến trình để tránh tranh chấp tài nguyên. Chạy thêm nhiều worker sẽ nhân bản mô hình và tăng RAM/VRAM.

Nếu dùng cấu hình và trọng số VietOCR đã có trong dự án, có thể đặt

```powershell
$env:VIETOCR_CONFIG_PATH = "models_weight/ocr/viet_ocr/config.yml"
$env:VIETOCR_WEIGHTS = "models_weight/ocr/viet_ocr/weights/mcocr_vietocr.pth"
```

Hãy dùng cặp cấu hình và trọng số đã được huấn luyện cùng nhau. Sau khi đổi biến, khởi động lại backend.
