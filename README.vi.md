# canhbao-cap

Chuyển bản tin cảnh báo lũ quét, sạt lở đất tiếng Việt sang chuẩn cảnh báo quốc tế CAP 1.2 (Common Alerting Protocol) hoặc JSON.

> **Bản thử nghiệm, tháng 12/2026.** Chưa có người dùng. Thư viện không dự báo và không thay bản tin chính thức. Khi có thiên tai, hãy theo bản tin chính thức và chính quyền địa phương.

## Vì sao cần

Bản tin lũ quét, sạt lở đất của Trung tâm Dự báo khí tượng thủy văn quốc gia ở dạng PDF, còn phần mềm cảnh báo nhiều nơi trao đổi bằng CAP. Mỗi dự án phải tự đọc bản tin, và cấp độ rủi ro rất dễ đọc nhầm: "Cấp 1; TP. Đà Nẵng: Cấp 2; TP. Huế: Cấp 3" nghĩa là mọi nơi cấp 1, trừ hai thành phố.

**Thư viện từ chối bản tin khi loại thiên tai, khu vực, cấp độ hoặc thời gian không rõ, chứ không đoán.**

## Cách dùng

Cần Python 3.10 trở lên, không cần thư viện nào khác.

```sh
pip install .
canhbao-cap samples/nhieu-tinh.txt --sender ban@example.org
canhbao-cap samples/nhieu-tinh.txt --format json
```

## Điều cần biết

- Trạng thái mặc định là `Draft`. Người dùng phải tự quyết định chuyển sang `Actual`.
- Mức nghiêm trọng của CAP mặc định là `Unknown`, vì chưa biết bảng quy đổi chính thức nào từ năm cấp độ rủi ro của Việt Nam. Cấp độ gốc luôn có trong `vn:risk-level`.
- `sender` là người phát tin CAP, không ghi tên cơ quan khí tượng.
- Nguyên văn bản tin luôn được giữ lại.

## Chưa làm được

- Bản tin lũ sông, mưa lớn, bão.
- Đọc thẳng tệp PDF và bảng xã ở phụ lục.
- Bản tin chỉ ghi vùng như "các tỉnh Bắc Bộ": thư viện từ chối.
- Mã xã, ranh giới trên bản đồ, tin cập nhật và tin hủy.

Kết quả thử trên 20 bản tin thật, kể cả lỗi ở lần chạy đầu, nằm trong [ACCURACY.md](ACCURACY.md).

## Tác giả

Hoàng Anh Vũ, giảng viên khoa học môi trường, Trường Đại học Quảng Bình. Đây là dự án cá nhân, không phải dịch vụ của trường hay cơ quan nhà nước. Bản đầu viết cùng trợ lý lập trình AI. Giấy phép MIT.
