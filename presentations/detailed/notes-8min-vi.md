# Cache Pollution · Lời thoại 8 phút

Does waiting for a second access reduce database reads?

Mốc thời gian dùng để tập nói, đã tính cả những chỗ dừng cho lớp đoán.

## 1. Does waiting for a second access reduce database reads?

**Thịnh · 0:00–0:31**

Nếu một sản phẩm chỉ có người xem đúng một lần, lưu nó vào cache có đáng không? Giả sử chỗ trống ấy đang dành cho một chiếc áo mà lát nữa có người quay lại xem. Nhóm mình thử một cách khá đơn giản: đợi đến lần xem thứ hai mới lưu. Hôm nay, tụi mình sẽ đếm xem cách đó tiết kiệm được bao nhiêu lần đọc database.

## 2. Will the blue shirt still be in cache?

**Thịnh · 0:31–1:01**

Trên màn hình là thứ tự khách mở bốn trang hàng. Ban đầu, cache đã có áo A và áo B, vừa đủ hai chỗ. Khách xem X, rồi Y, mỗi món đúng một lần. Sau đó có hai người quay lại xem A và B. Mọi người thử đoán, đến lượt xem lại A, trang web còn lấy được chiếc áo từ cache không?

## 3. Two-hit keeps A and B through the scan

**Công · 1:01–1:33**

Với LRU, đọc X xong thì lưu X, đọc Y xong thì lưu Y. Hai chiếc áo ban đầu đều mất chỗ. Đến A rồi B, trang lại phải xuống database. Two-hit chỉ ghi lại mã X và Y, nên vẫn lấy được A và B ngay trong cache. Cùng bốn lượt xem, một bên phải đọc bốn lần, bên kia chỉ hai. Đó là lý do tụi mình muốn thử tiếp.

## 4. A second look can cost a second read

**Công · 1:33–2:06**

Giờ thử một khách khác. Bạn này mở một mẫu áo mới ba lần liền, có thể để xem lại giá hay chọn màu. LRU đọc đúng một lần. Two-hit đọc lần đầu để trả cho khách, lần hai thấy đã có dấu mới đọc về và lưu. Phải đến lần thứ ba mới dùng được bản lưu ấy. Vậy tiết kiệm được ở chuỗi trước, nhưng lại tốn thêm ở chuỗi này.

## 5. How we introduced a scan

**Hậu · 2:06–2:37**

Tụi mình lấy thứ tự truy cập từ hai cụm cache của Twitter. Trong đoạn quét, nhóm thay một phần lượt truy cập bằng những mã chỉ xuất hiện một lần. Mức 25% nghĩa là cứ bốn lượt trong riêng đoạn ấy thì có một lượt được thay. Hai chính sách nhận cùng chuỗi và cùng số byte.

## 6. Two ways to count a read

**Hậu · 2:37–3:06**

Nhóm chạy 360 lượt mô phỏng để thử nhiều mức quét và dung lượng. Sau đó, trên cụm 052, nhóm dùng PostgreSQL để đếm từng câu SELECT thật. Có 20 lượt ở phần này. Mỗi lượt bỏ qua 2.000 yêu cầu đầu cho cache làm nóng, rồi đếm 10.000 yêu cầu kế tiếp. Theo mọi người, với mức quét 25%, bên nào sẽ đọc ít hơn?

## 7. Two-hit made 233 more database reads

**Thịnh · 3:06–3:34**

Kết quả đây. LRU đọc 7.588 lần, còn two-hit đọc 7.821 lần. Nghĩa là cứ mười nghìn lượt xem, chọn two-hit tốn thêm 233 lần xuống database, khoảng 3%. Cả năm lần chạy đều ra đúng hai con số đó. Vậy chuyện chiếc áo lúc nãy có sai không? Mình thử tách riêng ảnh hưởng của đợt quét sẽ rõ hơn.

## 8. The scan narrowed an existing gap

**Thịnh · 3:34–4:00**

Ngay cả khi chưa thêm lượt quét nào, two-hit đã đọc nhiều hơn LRU. Khi thêm quét, cứ mỗi nghìn yêu cầu, LRU tăng gần 21 lần đọc, còn two-hit tăng 14. Đúng là two-hit đỡ bị ảnh hưởng hơn. Chỉ có điều khoảng cách ban đầu lớn quá, nên đến cuối nó vẫn là bên đọc nhiều hơn.

## 9. Most extra reads came after the scan

**Thịnh · 4:00–4:32**

Chia 233 lượt chênh ra ba đoạn sẽ thấy một chi tiết khá bất ngờ. Trước khi quét, two-hit ít hơn bốn lượt. Trong lúc quét, nó nhiều hơn mười một. Sau khi quét xong mới là phần lớn nhất, thêm tới 226 lượt. Các số này cho biết chênh lệch nằm ở đâu. Chỉ nhìn chúng thì chưa biết chính xác khóa nào đã gây ra từng lần đọc thêm.

## 10. More familiar keys survived

**Thịnh · 4:32–5:01**

Quay lại hai chiếc áo quen. Ngoài thí nghiệm nhỏ, two-hit có thật sự giữ được những món hay xem không? Có. Trong số những khóa hay dùng đã có sẵn trước đợt quét, LRU còn 6 trên 11, còn two-hit giữ được 11 trên 13. Để ý mẫu số nhé: trước khi quét, hai cache vốn đã chứa hai tập hơi khác nhau.

## 11. LRU recovered 400 requests sooner

**Thịnh · 5:01–5:31**

Giữ được nhiều món quen hơn, liệu trang có trở lại nhịp cũ sớm hơn không? Nhóm xem tỷ lệ tìm thấy dữ liệu trong cache theo từng đoạn 200 yêu cầu. LRU đạt lại ngưỡng sau 800 yêu cầu, two-hit cần 1.200. Một phép đo đếm những món còn nằm trên kệ. Phép đo kia còn phụ thuộc khách tiếp theo thực sự hỏi mua món gì.

## 12. The result flipped on the other trace

**Công · 5:31–5:59**

Đổi sang cụm 017 thì câu chuyện đổi chiều. Cùng dung lượng 5% và mức quét 25%, mô phỏng cho thấy two-hit bớt khoảng 77 lần đọc mỗi nghìn yêu cầu. Trên cụm 052, nó lại thêm khoảng 56. Chiều chênh lệch đó giữ nguyên ở cả mười hai cấu hình của từng cụm. Với 017, nhóm mới có kết quả mô phỏng.

## 13. HTTP latency varied across runs

**Công · 5:59–6:28**

Còn khách có phải chờ lâu hơn không? Nhóm đo thời gian từ lúc gửi yêu cầu HTTP đến khi nhận phản hồi. Có lần two-hit nhanh hơn, cũng có lần chậm hơn. Chênh lệch p95 ở giữa năm cặp gần như bằng không. Từ các lần đo này, tụi mình chưa thấy lợi thế rõ ràng về độ trễ cho bên nào.

## 14. Remembering keys takes space

**Công · 6:28–6:59**

Chỗ để ghi nhớ X và Y cũng phải lấy từ đâu đó. Ở cấu hình này, two-hit trích khoảng một phần mười ngân sách để giữ mã, nên chỗ thật sự dành cho nội dung ít đi. Hai bên vẫn có cùng tổng ngân sách. Đây là số byte nhóm tính bên trong cache, chứ nhìn bảng này mình chưa biết cả chương trình dùng bao nhiêu RAM.

## 15. One run, two counting boundaries

**Hậu · 6:59–7:29**

Nếu mở nhật ký, mọi người có thể thấy 9.452 lần trượt, trong khi nãy giờ nhóm nói 7.821. Cả hai đều đúng. Nhật ký tính từ lúc cache còn lạnh, còn bảng kết quả bỏ 2.000 yêu cầu đầu. Hậu chạy lại trên máy thứ hai và thu được đúng các số đếm. Riêng thời gian phản hồi thì nhóm giữ kết quả từng máy riêng.

## 16. For cluster052, we would keep LRU

**Thịnh · 7:29–8:00**

Nếu vận hành đúng cấu hình 052 này và muốn bớt truy vấn, nhóm mình giữ LRU. Còn với 017, kết quả đủ để tụi mình muốn thử two-hit trên database thật. Quay lại chiếc áo: giữ được nó qua đợt quét là có ích. Nhưng để biết có đáng dành chỗ hay không, mình còn phải xem những người khách sau đó muốn tìm gì. Cảm ơn mọi người.

## Tài liệu đối chiếu

- [OFFICIAL_RESULTS_INDEX.md](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/OFFICIAL_RESULTS_INDEX.md)
- [F4_SCIENTIFIC_ANALYSIS.md](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/F4_SCIENTIFIC_ANALYSIS.md)
- [F3_EXECUTION_REPORT.md](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/F3_EXECUTION_REPORT.md)
- [Dữ liệu Twitter (OSDI 2020)](https://www.usenix.org/conference/osdi20/presentation/yang)
- [PRESENTATION_NUMBERS.md](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/PRESENTATION_NUMBERS.md)
- [paired_comparisons.csv](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/official/thinh/thinh-20261129T053133Z-655d9af6/evaluation/paired_comparisons.csv)
- [execution.txt](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/execution.txt)
- [CROSS_MACHINE_COMPARISON.md](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/CROSS_MACHINE_COMPARISON.md)
- [RECOMMENDATIONS_AND_LIMITATIONS.md](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/RECOMMENDATIONS_AND_LIMITATIONS.md)
