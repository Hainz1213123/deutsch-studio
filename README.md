# DeutschStudio: Ứng Dụng Học Tiếng Đức Cá Nhân

Ứng dụng học tiếng Đức chạy được cả **trực tiếp trên GitHub Pages** (không cần server, lưu dữ liệu ngay trên trình duyệt bằng `localStorage`) lẫn **cục bộ trên máy Mac** (Python 3 + SQLite), gồm đầy đủ 5 kỹ năng:

1. **Tra từ & Ghi nhớ thông minh**: Nhập từ tiếng Đức để xem nghĩa tiếng Việt, cấu tạo/gốc từ, ví dụ dễ nhớ (kèm nghe phát âm từng câu), mẹo ghi nhớ (có thể tự sửa), đồng thời tự sửa lỗi chính tả và từ chối từ vô nghĩa.
2. **Hình ảnh & Video liên quan**: Tự động tìm ảnh minh họa từ Wikipedia/Wikimedia Commons, hỗ trợ dán link ảnh riêng, nhúng video phát âm thực tế từ YouGlish tiếng Đức hoặc YouTube.
3. **Sổ từ vựng & 5 chế độ Quiz**: Lưu toàn bộ từ đã học, theo dõi độ thành thạo 5 mức và luyện tập qua 5 chế độ: Trắc nghiệm nghĩa, Chọn `der / die / das`, Nghe và gõ từ, Điền chỗ trống, và Flashcard.
4. **Luyện Nghe & Phát âm theo**: Nghe ở tốc độ chuẩn `1.0x` hoặc chậm `0.65x`, nghe giọng bản xứ (khi có), luyện đọc với nhận diện giọng nói tiếng Đức (`de-DE`) và tự ghi âm đối chiếu.
5. **Đoạn văn tổng hợp**: Tự động chọn một phần các từ bạn đã học để tạo thành đoạn văn hoặc hội thoại tiếng Đức kèm bản dịch song ngữ, nghe cả đoạn và bấm trực tiếp vào từng từ được tô sáng để ôn lại nghĩa và mẹo nhớ.

## Đưa lên GitHub Pages (miễn phí, mở trên mọi thiết bị)

Thư mục `deutsch-app/` đã được cấu hình sẵn `.gitignore` (loại trừ `data/deutsch_app.db` cá nhân), `static/client_backend.js`, `static/dictionary.json`, `static/.nojekyll` và workflow `.github/workflows/deploy-pages.yml`.

1. Tạo một repository mới trên GitHub (ví dụ `deutsch-studio`).
2. Đẩy mã nguồn trong thư mục `deutsch-app/` lên nhánh `main`:
   ```bash
   cd "deutsch-app"
   git add .
   git commit -m "Deploy DeutschStudio"
   git branch -M main
   git remote add origin https://github.com/<TEN_GITHUB_CUA_BAN>/<TEN_REPO>.git
   git push -u origin main
   ```
3. Trên GitHub, vào **Settings → Pages → Build and deployment → Source**, chọn **GitHub Actions**.
4. Sau khoảng 30–60 giây, trang web của bạn sẽ chạy tại:
   `https://<TEN_GITHUB_CUA_BAN>.github.io/<TEN_REPO>/`

## Cách chạy cục bộ trên macOS

- **Cách 1 (Nhanh nhất)**: Nhấp đúp vào tệp `start.command` trong thư mục `deutsch-app/`. Trình duyệt sẽ tự mở tại `http://127.0.0.1:8765`.
- **Cách 2 (Terminal)**:
  ```bash
  cd "deutsch-app"
  python3 server.py
  ```
  Sau đó mở trình duyệt tại `http://127.0.0.1:8765`.

## Tuỳ chọn nâng cao (Gemini API Key)

Ứng dụng hoạt động đầy đủ ngay cả khi **không** có API key nhờ bộ từ điển tinh chọn, Wiktionary, LanguageTool và bộ phân tích cấu tạo từ tiếng Đức. Nếu muốn tra cứu AI linh hoạt hơn và tạo truyện phong phú hơn, mở **Cài đặt** trên góc phải và dán Gemini API Key (key chỉ lưu trên thiết bị/trình duyệt của bạn, không đẩy lên GitHub).
