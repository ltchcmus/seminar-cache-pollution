# Cache Pollution — Bản thuyết trình ngắn

**Thời lượng dự kiến:** 7 phút 37 giây, chừa 23 giây cho chuyển trang. Các mốc dưới đây dùng để tập nói; nhóm có thể đổi người trình bày.

## 01. A second look at cache pollution

**Thịnh · 0:00–0:26**

Bạn vừa xem một chiếc áo, rồi quay lại xem lần nữa. Trong lúc đó, trang đã quét qua cả loạt sản phẩm khác. Liệu chiếc áo còn trong bộ nhớ đệm không? Nhóm mình thử một quy tắc khá đơn giản: chờ đến lần được hỏi thứ hai mới lưu dữ liệu. Câu hỏi là liệu cách này có giảm số lần xuống cơ sở dữ liệu và giúp cache phục hồi sớm hơn hay không.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/F4_SCIENTIFIC_ANALYSIS.md)

## 02. Three places a key can be

**Công · 0:26–0:50**

Mình phân biệt ba chỗ có thể gặp A. Trong cơ sở dữ liệu có đầy đủ nội dung của A. Trong phần lưu dữ liệu của cache, có A thì trả lời được ngay. Còn bảng dấu chỉ nhớ rằng A vừa được hỏi. Tìm thấy dấu vẫn phải xuống cơ sở dữ liệu để lấy nội dung.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/F4_SCIENTIFIC_ANALYSIS.md)

## 03. When does A become a hit?

**Công · 0:50–1:18**

Thử hỏi A ba lần liên tiếp, bắt đầu từ cache trống. LRU đọc A ở lần đầu rồi lưu ngay, nên hai lần sau đều trúng. Với Two-hit, lần đầu chỉ ghi dấu. Lần hai thấy dấu, vẫn phải đọc A rồi mới lưu. Đến lần ba mới trúng, với điều kiện A chưa bị đẩy ra.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/F4_SCIENTIFIC_ANALYSIS.md)

## 04. The price of remembering A

**Công · 1:18–1:43**

Để so công bằng, hai chính sách có cùng tổng số byte. LRU dùng hết cho các mục đang lưu. Two-hit dành mười phần trăm để ghi dấu, nên phần chứa nội dung chỉ còn khoảng chín mươi phần trăm. Trong cấu hình PostgreSQL, bảng dấu được dành 36.047 byte. Đó là ngân sách logic, không phải mức tăng RAM của cả tiến trình.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/F4_SCIENTIFIC_ANALYSIS.md)

## 05. What does a fair scan test look like?

**Hậu · 1:43–2:03**

Từ ví dụ chiếc áo, mình chuyển sang phép đo thật. Nhóm giữ nguyên thứ tự truy cập và dung lượng ở mỗi cặp so sánh. Chỉ trong pha quét, một phần request được thay bằng những khóa xuất hiện đúng một lần. Phần sau quét vẫn giống nhau, để hai chính sách có cơ hội phục hồi trên cùng một chuỗi.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/F3_EXECUTION_REPORT.md)

## 06. Two views of the same policy

**Hậu · 2:03–2:38**

Nhóm lấy dữ liệu truy cập từ hai cụm cache của Twitter. Mô phỏng thử nhiều dung lượng, nhiều mức quét và thêm LFU để đối chiếu. Phần PostgreSQL thu hẹp còn cụm 052, dung lượng năm phần trăm, với hai mức quét. Mỗi điều kiện lặp năm lần. Tổng cộng có 360 lượt mô phỏng và 20 lượt chạy trên cơ sở dữ liệu.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/F3_OFFICIAL_VERIFICATION_REPORT.md)

## 07. How we measured recovery

**Hậu · 2:38–3:07**

Sau pha quét, nhóm chia request thành các cửa sổ bằng nhau. Trong mỗi cửa sổ, so tỷ lệ hit với chính sách đó ở cửa sổ tương ứng của lần chạy không quét. Ba cửa sổ liên tiếp đạt ít nhất chín mươi lăm phần trăm mức đối chứng thì mới tính là phục hồi. Đơn vị là số request sau quét.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/F4_SCIENTIFIC_ANALYSIS.md)

## 08. Which policy will read less?

**Thịnh · 3:07–3:25**

Trước khi mở kết quả, mọi người thử chọn một bên. Ở cụm 052, nếu một phần tư yêu cầu trong pha quét là khóa chỉ xuất hiện một lần, mình nên dùng LRU hay Two-hit để giảm truy vấn? Hãy nhớ cả hai yếu tố: lọc khóa dùng một lần có lợi, còn lần đọc thứ hai và bảng dấu đều có chi phí.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/PRESENTATION_NUMBERS.md)

## 09. Two-hit made more database reads

**Thịnh · 3:25–4:01**

Nhìn cặp hai mươi lăm phần trăm. LRU cần 758,8 lượt SELECT trên một nghìn yêu cầu. Two-hit cần 782,1. Chênh lệch là 23,3 lượt, tức tăng 3,07 phần trăm. Cả năm lần lặp đều cho cùng số đếm. Ở mức không thêm quét, Two-hit cũng đã đọc nhiều hơn LRU.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/PRESENTATION_NUMBERS.md)

## 10. Most of the gap came after the scan

**Thịnh · 4:01–4:31**

Trong một lượt chạy có quét, Two-hit đọc nhiều hơn 233 lần trên mười nghìn yêu cầu được tính điểm. Bóc ra theo pha sẽ thấy: trước quét ít hơn bốn, trong lúc quét nhiều hơn mười một, còn sau quét nhiều hơn tới 226. Phần lớn chênh lệch đến khi lượt quét đã kết thúc.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/F4_SCIENTIFIC_ANALYSIS.md)

## 11. The read effect flips between traces

**Thịnh · 4:31–5:05**

Mỗi ô ở đây là số lượt đọc mô phỏng của Two-hit trừ LRU, trên một nghìn yêu cầu. Âm nghĩa là Two-hit tốt hơn. Cả mười hai ô của cụm 017 đều âm, còn cả mười hai ô của cụm 052 đều dương. Chỉ đổi trace đã đảo chiều kết quả ở mọi cấu hình dung lượng và scan mà nhóm thử.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/PRESENTATION_NUMBERS.md)

## 12. Hot keys survived. Recovery took longer.

**Thịnh · 5:05–5:40**

Ở mức quét hai mươi lăm phần trăm, LRU giữ được sáu trong mười một hot key mà nó đã lưu trước đó. Two-hit giữ được mười một trong mười ba. Nhưng LRU đạt ngưỡng phục hồi sau 800 request, còn Two-hit cần 1.200. Giữ lại tỷ lệ hot key cao hơn không đảm bảo toàn bộ chuỗi sau quét sẽ đạt hit rate đối chứng sớm hơn.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/F4_SCIENTIFIC_ANALYSIS.md)

## 13. What did the policy cost?

**Công · 5:40–6:11**

Ở mức quét hai mươi lăm phần trăm, trung vị chênh lệch p95 theo cặp gần bằng không. Có lần Two-hit nhanh hơn, có lần chậm hơn. Về bộ nhớ, lúc kết thúc Two-hit dùng khoảng 323 nghìn byte cho dữ liệu đang lưu và 36 nghìn byte cho dấu khóa. Hai con số này cùng nằm trong ngân sách đã ấn định.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/PRESENTATION_NUMBERS.md)

## 14. What reproduced on the second machine?

**Hậu · 6:11–6:35**

Hậu chạy lại toàn bộ ma trận trên một máy khác. Cả hai bộ kết quả đều qua kiểm chứng. Toàn bộ 21,84 triệu quyết định trúng hay trượt đều khớp, cùng số lượt đọc và kết quả phục hồi. Độ trễ và thông lượng thì khác theo máy, nên nhóm giữ riêng năm lần lặp của từng bên.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/CROSS_MACHINE_COMPARISON.md)

## 15. Demo: read the final run receipt

**Hậu · 6:35–7:07**

Đây là các trường trích từ dòng cuối trong nhật ký chạy thật. Mã lượt cho biết đúng cụm, dung lượng, mức scan, chính sách và lần lặp. Lượt này có mười hai nghìn request tính cả warmup. Còn bảng kết quả chính dùng mười nghìn request sau warmup. Khi so một con số với log, nhớ kiểm tra mẫu số trước.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/execution.txt)

## 16. Which policy would we deploy?

**Thịnh · 7:07–7:37**

Nếu ưu tiên giảm truy vấn trên cấu hình PostgreSQL đã đo, nhóm mình chọn LRU. Nếu workload giống cụm 017, Two-hit đáng để thử với cơ sở dữ liệu thật. Quay lại chiếc áo A: biết nó sống sót qua lượt quét là một tín hiệu tốt, nhưng mình vẫn cần đếm tổng số lần xuống kho trước khi chọn cách vận hành.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/OFFICIAL_RESULTS_INDEX.md)
