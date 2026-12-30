# OpenSight Mobile

Ứng dụng Expo, React Native và TypeScript để quét tài liệu, nhận kết quả OCR từ backend AI và đọc văn bản bằng giọng nói của thiết bị.

## Luồng hiện tại

1. Cấp quyền camera và mở màn hình quét.
2. Khi bật **Tự quét**, ứng dụng chụp ảnh xem trước định kỳ, kiểm tra vùng giấy, độ nét và mức thay đổi giữa hai ảnh ngay trên thiết bị. Hướng dẫn có thể yêu cầu dịch trái, phải hoặc giữ điện thoại yên. Cảnh báo giọng nói có khoảng nghỉ để tránh lặp liên tục.
3. Khi có đủ các lần xem trước ổn định, ứng dụng tự chụp ảnh. Người dùng cũng có thể nhấn **Chụp và đọc**. Nếu xem trước tự động thất bại nhiều lần, ứng dụng chuyển sang chụp thủ công.
4. Màn hình hiển thị trạng thái đang xử lý trong lúc gửi ảnh đến `POST /ocr`.
5. Backend trả toàn bộ JSON OCR. Mobile lấy `full_text` để hiển thị và đọc trên màn hình đọc. Nếu văn bản rỗng hoặc kết nối lỗi, ứng dụng báo để người dùng thử lại.

Vùng hướng dẫn có chiều cao cố định theo cỡ chữ hệ thống để thông báo dài ngắn không làm camera dịch chuyển. Kiểm tra xem trước dùng ảnh chụp định kỳ và các quy tắc xử lý ảnh đơn giản, nên có thể bị ảnh hưởng bởi nền sáng, ánh sáng yếu hoặc giấy cùng màu nền. Đây chưa phải luồng phân tích từng khung hình video.

## Chạy trên máy phát triển

Chạy từ thư mục gốc dự án trong PowerShell. Cài Node.js tương thích với phiên bản Expo của dự án và cài thư viện.

```powershell
cd mobile
npm install
$env:EXPO_PUBLIC_AI_API_URL = "http://IP_MAY_TINH:8000"
npx expo start
```

Thay `IP_MAY_TINH` bằng địa chỉ LAN của máy chạy backend. Điện thoại và máy tính cần truy cập được nhau. Không dùng `localhost` trên điện thoại để trỏ tới máy tính. Nếu không đặt biến môi trường, ứng dụng dùng địa chỉ dự phòng trong `src/shared/services/api.ts`. Khởi động lại Expo sau khi đổi biến.

Mở ứng dụng trên thiết bị bằng Expo Go nếu các tính năng được hỗ trợ, hoặc dùng development build. Cấp quyền camera khi được hỏi. Để thử đọc, kiểm tra bộ đọc văn bản và âm lượng trên thiết bị.

## Hợp đồng với backend

- `POST /ocr` nhận ảnh qua multipart với trường `file`. Mobile gửi ảnh JPEG và chờ tối đa 180 giây theo cấu hình Axios.
- Phản hồi có `image`, `metrics`, `doc_type`, `summary_mode`, `speech_summary`, `full_text`, `layout`. Hàm `analyzeImage` chỉ chuyển `full_text` cho giao diện.
- Mobile chưa dùng các trường bố cục, điểm tin cậy hay tóm tắt để hiển thị. Backend in JSON đầy đủ ra console khi xử lý thành công.
- Luồng hiện tại đọc văn bản đầy đủ. Chọn đọc tóm tắt và chế độ chọn loại tài liệu chưa được nối vào giao diện này.

Xem [README backend AI](../backend/ai-services/README.md) để chạy API và xem cấu trúc kết quả.

## Giọng đọc

Màn hình đọc dùng `expo-speech` với tiếng Việt và chuyển sang giọng tiếng Anh cho một số từ khóa tiếng Anh được khai báo trong `DocumentSpeech.ts`. Văn bản dài được chia thành các đoạn để đọc. Người dùng có thể điều chỉnh tốc độ, cao độ, âm lượng và giọng có sẵn trên thiết bị, dừng hoặc đọc lại. Khả năng phát âm phụ thuộc bộ giọng của hệ điều hành.

## Các tệp chính

| Tệp | Vai trò |
| --- | --- |
| `src/features/scan/screens/ScanScreen.tsx` | Camera, hướng dẫn, tự chụp và trạng thái xử lý |
| `src/features/scan/services/PreviewService.ts` | Phân tích ảnh xem trước và tạo hướng dẫn |
| `src/features/scan/api/ScanApi.ts` | Gửi ảnh, nhận JSON và lấy `full_text` |
| `src/features/scan/hooks/useAnalyzeImage.ts` | Quản lý trạng thái gọi OCR |
| `src/features/reading/ReadingScreen.tsx` | Hiển thị và điều khiển đọc |
| `src/features/reading/services/DocumentSpeech.ts` | Chia văn bản và nhận diện từ khóa tiếng Anh |
| `src/shared/services/api.ts` | Địa chỉ API và thời gian chờ |

## Kiểm tra

```powershell
npx tsc --noEmit
npx expo lint
```

Khi thử trên điện thoại, kiểm tra cả tự chụp, chụp thủ công, tài liệu mờ, lỗi kết nối và việc đọc lại văn bản dài.
