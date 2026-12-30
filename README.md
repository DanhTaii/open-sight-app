# OpenSight

AI-powered mobile application supporting visually impaired users in reading Vietnamese documents.

## Overview

OpenSight is a mobile application designed to assist visually impaired users in accessing printed documents, tables, and text through AI-powered image processing, text recognition, summarization, and text-to-speech.

## Tech Stack

- **Mobile:** React Native, Expo, TypeScript
- **AI Backend:** FastAPI, Python
- **Core Backend:** Spring Boot, Java
- **Database:** PostgreSQL
- **AI:** OCR, Vietnamese Text Summarization
- **Speech:** Text-to-Speech

## Project Structure

- `mobile/` - Mobile application
- `backend/ai-service/` - AI processing services
- `backend/core-service/` - Core backend services
- `docs/` - Project documentation
- `infrastructure/` - Infrastructure and deployment configurations

## Development Status

- [ ] Project initialization
- [ ] Mobile application
- [ ] AI service
- [ ] Core backend
- [ ] OCR integration
- [ ] Document summarization
- [ ] Text-to-speech
- [ ] Integration testing

## Quét và đọc tài liệu

Ứng dụng hỗ trợ tự quét theo ảnh xem trước định kỳ, cảnh báo bằng giọng nói, chọn loại tài liệu, đọc toàn văn hoặc bản tóm tắt, và điều chỉnh giọng đọc. Có thể tắt tự quét và dùng nút **Chụp và đọc**.

### Chạy trên điện thoại

Trong PowerShell, mở thư mục dự án rồi chạy AI backend trong một cửa sổ riêng.

```powershell
cd backend/ai-services
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Nếu chưa có môi trường Python, tạo môi trường và cài các thư viện trong `requirements.txt` trước. Các mô hình OCR và bố cục có thể cần tải trọng số ở lần chạy đầu.

Trong cửa sổ thứ hai, thay địa chỉ dưới đây bằng IP LAN của máy chạy backend. Điện thoại và máy tính cần kết nối được với nhau.

```powershell
cd mobile
$env:EXPO_PUBLIC_AI_API_URL = "http://192.168.1.174:8000"
npx expo start
```

Cấp quyền camera khi ứng dụng yêu cầu. Trên iOS, kiểm tra chế độ im lặng nếu không nghe giọng đọc. Thiết bị cần có bộ đọc tiếng Việt để phát âm thanh tiếng Việt.

### Cách hoạt động và giới hạn

- Tự quét dùng ảnh chụp xem trước theo chu kỳ và phân tích trên điện thoại. Cách này hoạt động tốt hơn với giấy sáng trên nền tối, đủ ánh sáng. Các ngưỡng phát hiện và độ nét cần hiệu chỉnh trên thiết bị thực tế. Nếu không phát hiện được giấy, dùng chế độ chụp thủ công.
- Backend dùng OCR, dấu hiệu từ khóa và bố cục để phân loại. Hóa đơn và bảng có thể bị phân loại sai. Người dùng có thể chọn loại trước khi chụp.
- Bản tóm tắt chọn câu từ văn bản OCR. Cần kiểm tra các ý quan trọng và lỗi OCR khi sử dụng. Hàng bảng được ghép theo vị trí dòng, chưa bảo đảm khôi phục chính xác ô gộp hoặc cột.
- Giọng tiếng Anh được dùng cho một số từ khóa và chữ viết tắt phổ biến. Danh sách giọng và khả năng phát phụ thuộc thiết bị.

### Kiểm tra

```powershell
cd backend/ai-services
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

```powershell
cd mobile
npx tsc --noEmit
npx expo lint
```

Kiểm thử trên điện thoại nên bao gồm giấy bị rung, lệch khung, thiếu sáng, hóa đơn, bảng nhiều cột, văn bản dài và ảnh không phải tài liệu.
