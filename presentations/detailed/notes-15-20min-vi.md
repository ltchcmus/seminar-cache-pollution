# Cache Pollution · Lời thoại 17 phút 30 giây

Does waiting for a second access reduce database reads?

Mốc thời gian dùng để tập nói, đã tính cả những chỗ dừng cho lớp đoán.

## 1. Does waiting for a second access reduce database reads?

**Thịnh · 0:00–1:00**

Nếu một sản phẩm chỉ có người xem đúng một lần, lưu nó vào cache có đáng không? Chắc nhiều bạn sẽ bảo là cứ lưu đi, biết đâu lát nữa có người xem lại. Mình cũng sẽ chọn như vậy, nếu trên kệ còn chỗ. Nhưng giả sử kệ đã đầy. Muốn đặt món mới lên, mình phải cất đi một chiếc áo mà từ sáng tới giờ khá nhiều người đã hỏi.

Trang bán hàng cũng gặp một lựa chọn tương tự. Mỗi lần cache không có món khách cần, trang phải hỏi database. Lấy được dữ liệu rồi, mình có nên giữ luôn một bản cho lượt sau? Hay cứ trả cho khách trước, chờ đến khi có người hỏi lần nữa mới dành chỗ cho nó? Nhóm mình thử cả hai cách. Để mọi người dễ hình dung cái được và cái mất, mình bắt đầu bằng đúng hai chiếc áo.

## 2. Will the blue shirt still be in cache?

**Thịnh · 1:00–1:58**

Cứ gọi chiếc áo xanh là A, chiếc còn lại là B. Cả hai đều đã có sẵn trong cache, và trên cái kệ minh họa của mình chỉ để được hai món. Bây giờ một bạn lướt sang sản phẩm X, rồi sang Y. X và Y đều mới gặp lần đầu, và từ đây đến hết ví dụ, chẳng ai xem lại chúng. Sau đó có người mở lại trang của A, rồi một người nữa mở B.

Mình dừng ở đây một chút. Nếu cứ lấy sản phẩm nào về cũng cho lên kệ, đến lúc khách hỏi A thì trên kệ đang có gì? [Dừng để lớp đoán.] Có bạn sẽ trả lời X với Y. Đúng rồi. Thế nếu mình chỉ ghi ra giấy hai cái mã X và Y, còn áo thì vẫn để nguyên? Công đi tiếp bốn lượt này giúp mình nhé.

## 3. Two-hit keeps A and B through the scan

**Công · 1:58–3:04**

Mình đọc theo hàng đầu tiên nhé. LRU là cách chọn món bị đẩy ra khi hết chỗ: món lâu nhất chưa được hỏi sẽ ra trước. Trong bản LRU mà nhóm dùng làm mốc, một món vừa đọc từ database về sẽ được cho vào cache ngay. Vậy X vào, rồi Y vào. Đến khi khách hỏi lại A thì A đã mất chỗ. Lấy A về xong, khách hỏi B, mình lại phải đi lấy B. Bốn yêu cầu, cả bốn đều phải đọc database.

Còn với two-hit, X và Y vẫn cần đọc để trả cho hai người khách đầu. Nhưng đọc xong, cache chỉ nhớ mã của chúng. A và B vẫn còn, nên hai người khách sau lấy được ngay. Đếm hết chuỗi thì chỉ có hai lần đọc. Ví dụ này bắt đầu khi hai áo đã có sẵn. Phần giấy ghi mã mình tạm để riêng cho dễ theo dõi, còn khi chạy thật thì từng byte ghi mã đều tính vào ngân sách.

## 4. A second look can cost a second read

**Công · 3:04–4:11**

Giờ lấy cũng chiếc áo A ấy, nhưng bắt đầu từ lúc chưa ai xem. Khách mở trang một lần, đóng lại, rồi quay lại xem giá, sau đó mở thêm lần nữa để chọn cỡ. Ba lượt liền nhau, cache đang trống. Lần đầu cả hai cách đều phải hỏi database. Điểm khác nhau nằm ở lúc đã trả xong cho khách: LRU giữ luôn thông tin chiếc áo, còn two-hit chỉ giữ mã A.

Sang lượt thứ hai, LRU trả lời ngay. Two-hit mở sổ thấy chữ A, biết có người vừa hỏi mẫu này, nhưng trong sổ đâu có giá hay danh sách cỡ áo. Nó vẫn phải đọc thêm lần nữa rồi mới lưu nội dung. Đến lần thứ ba thì cả hai đều phục vụ được từ cache. Giờ mình có hai dự đoán trái nhau và ví dụ nào nghe cũng hợp lý. Muốn chọn giữa chúng, mình cần xem khách thực sự quay lại theo kiểu nào. Hậu sẽ nói về dữ liệu nhóm dùng.

## 5. How we introduced a scan

**Hậu · 4:11–5:20**

Nhóm lấy thứ tự truy cập đã ẩn danh từ hai cụm cache của Twitter, ký hiệu 017 và 052. Ví dụ áo là để kể cho dễ hiểu. Trong dữ liệu gốc, tụi mình chỉ cần biết lượt nào hỏi lại cùng một mã. Giữ thứ tự đó rất quan trọng. Cũng là một trăm lượt hỏi A, nhưng dồn sát nhau hay cách nhau hàng nghìn lượt sẽ cho hai câu chuyện khác nhau.

Để chủ động tạo một đợt quét, nhóm chọn riêng một đoạn ở giữa. Ở mức 25%, nhóm thay một phần tư yêu cầu trong đoạn đó bằng các mã mới, mỗi mã chỉ xuất hiện đúng một lần. Đoạn trước và đoạn sau giữ nguyên giữa cặp có quét và cặp đối chứng. Hai chính sách cùng nhận một chuỗi, cùng ngân sách byte. Các yêu cầu được gửi lần lượt. Vì vậy khi tụi mình nói “quét”, mọi người cứ hiểu là đổi loại món được hỏi trong một đoạn, chứ tốc độ gửi yêu cầu không đột ngột tăng lên.

## 6. Two ways to count a read

**Hậu · 5:20–6:24**

Tụi mình cần hai kiểu thử vì mỗi kiểu trả lời được một phần. Mô phỏng cho phép đổi nhanh dung lượng, mức quét và cụm dữ liệu. Cache trượt một lượt thì mô hình ghi nhận một lần lẽ ra phải lấy dữ liệu phía sau. Tổng cộng có 360 lượt chạy. Trong số đó có cả một chính sách phụ để tham khảo, còn phần mình trình bày tập trung vào cặp LRU và two-hit.

Để biết PostgreSQL thật sự nhận bao nhiêu câu SELECT, nhóm nối ứng dụng với database và phát lại yêu cầu HTTP. Ở bước này tụi mình thu hẹp về cụm 052, dung lượng 5%, so trường hợp có quét 25% với đối chứng 0%. Hai chính sách, mỗi cấu hình lặp năm lần, thành 20 lượt. Mỗi lượt phát 12.000 yêu cầu. Nhóm dùng 2.000 lượt đầu để cache có dữ liệu rồi mới bắt đầu đếm. Nếu phải đoán ngay bây giờ, mọi người nghiêng về bên nào?

## 7. Two-hit made 233 more database reads

**Thịnh · 6:24–7:25**

Nếu lúc nãy bạn nghiêng về two-hit thì mình hiểu vì sao. Trong ví dụ đó, cả hai chiếc áo khách muốn xem đều còn nguyên trên kệ. Nhưng ở cụm 052, đếm hết mười nghìn yêu cầu sau khi làm nóng thì LRU gửi 7.588 câu SELECT, còn two-hit gửi 7.821. Lấy số sau trừ số trước ra 233. Với mỗi nghìn yêu cầu, database nhận thêm khoảng 23 câu, tăng hơn 3% so với LRU. Cả năm cặp chạy đều cho đúng mức chênh này.

Chỗ này mình nói kỹ một chút về chữ “đọc”. Nhóm có thể đếm xem bao nhiêu câu SELECT đã tới PostgreSQL. Từ số đếm đó, mình chưa thể bảo bản thân một câu SQL chạy nhanh hơn hay chậm đi. Khách phải đợi bao lâu còn là một phép đo khác, lát nữa Công sẽ nói. Còn ngay bây giờ có một câu hỏi khá hay: có phải đợt quét đã làm two-hit thua mất 233 lượt không?

## 8. The scan narrowed an existing gap

**Thịnh · 7:25–8:28**

Muốn trả lời câu đó, mình phải nhìn cả cột không quét. Khi chưa thay yêu cầu nào, cứ mỗi nghìn lượt, LRU đọc 738 lần, còn two-hit đã đọc hơn 768 lần. Tức là trước khi thêm đợt quét vào thí nghiệm, giữa hai cách đã có khoảng cách hơn 30 lần đọc. Bây giờ mới so từng cách với chính nó. Thêm quét thì LRU tăng 20,8, còn two-hit tăng 14 lần đọc trên một nghìn yêu cầu.

Nếu mục tiêu là xem ai bị đợt quét tác động mạnh hơn, LRU tăng nhiều hơn thật. Nếu mình là người phụ trách database và cần biết cuối buổi bên nào gửi đến ít việc hơn, câu trả lời vẫn là LRU. Hai kết luận đi cùng nhau được, vì điểm xuất phát của hai bên khác nhau. Để xem phần chênh cuối cùng xuất hiện ở đoạn nào, mình tách mười nghìn yêu cầu ra theo đúng thứ tự chạy.

## 9. Most extra reads came after the scan

**Thịnh · 8:28–9:36**

Ở trang này mình đổi về số câu SELECT đếm được trong từng đoạn. Mọi người nhìn dấu trước mỗi số nhé. Dấu trừ nghĩa là two-hit đọc ít hơn LRU. Trong đoạn trước khi quét, hai bên gần như ngang nhau, two-hit ít hơn bốn. Vào đúng lúc hàng loạt khóa mới xuất hiện, two-hit lại nhiều hơn mười một. Phần dễ bỏ qua là lúc đợt quét đã kết thúc: ở đó two-hit đọc nhiều hơn tới 226 câu. Cộng cả ba số lại vừa đúng 233.

Có khi nhìn hàng cuối mình sẽ nghĩ phần quét đã gây ra hết 226 câu ấy. Nhưng đây là so hai chính sách trong cùng lượt có quét. Cả trên chuỗi đối chứng, hai cache cũng có thể giữ những món khác nhau. Bảng này giúp mình tìm đúng đoạn để xem tiếp. Muốn quy từng lượt đọc cho việc chờ lần hai, cho thiếu chỗ, hay cho một chiếc áo cụ thể, mình còn phải làm thêm phép thử tách riêng những yếu tố đó.

## 10. More familiar keys survived

**Thịnh · 9:36–10:45**

Nhớ lại dự đoán ban đầu của nhóm: bỏ qua các món chỉ ghé một lần có thể giữ được đồ quen. Nhóm kiểm tra chuyện này bằng cách ghi lại những khóa hay được hỏi và đang có sẵn trong từng cache ngay trước đợt quét. Khi hết quét, mình quay lại đếm xem trong danh sách ban đầu còn bao nhiêu khóa ở đó. Với LRU, còn sáu trong số mười một. Với two-hit, còn mười một trong số mười ba.

Có một chi tiết nhỏ nhưng nếu bỏ qua thì rất dễ kể sai. Hai mẫu số là mười một và mười ba. Hai bên đã có danh sách ban đầu riêng, vì ngay từ trước lúc quét, chúng đã chọn lưu khác nhau rồi. Dù vậy, xét theo phần danh sách mỗi bên giữ lại được, two-hit rõ ràng làm được việc mà nhóm trông đợi. Cái thú vị là một bức ảnh chụp chiếc kệ đúng lúc hết quét chưa nói được chuyện gì xảy ra khi những khách tiếp theo bước vào.

## 11. LRU recovered 400 requests sooner

**Thịnh · 10:45–11:52**

Giả sử mình quay lại cửa hàng sau một đợt đông khách và thấy áo quen vẫn còn khá nhiều. Mình sẽ dễ nghĩ là xong rồi, cửa hàng phục vụ lại như cũ được rồi. Nhưng nếu khách kế tiếp cứ hỏi đúng những cỡ áo đang thiếu, nhân viên vẫn phải chạy xuống kho. Bởi vậy nhóm đo thêm quá trình sau đợt quét, bằng những lượt truy cập thật sự xảy ra tiếp theo.

Cứ mỗi 200 yêu cầu, nhóm tính lại tỷ lệ lấy được dữ liệu từ cache, rồi so với đoạn tương ứng trong lượt đối chứng của chính sách đó. Phải đạt ít nhất 95% mức đối chứng trong ba đoạn liền nhau thì mới ghi nhận là đã phục hồi. LRU đạt ở lượt thứ 800 sau quét. Two-hit cần đến lượt thứ 1.200. Cả hai đều phục hồi ở cả năm lần lặp. Phần chênh 400 ở đây tính bằng số yêu cầu, nên khi nói mình tránh đổi nó thành số giây khách phải chờ.

## 12. The result flipped on the other trace

**Công · 11:52–12:56**

Vậy có nên kết luận rằng two-hit không đáng dùng không? Mình thử giữ nguyên hai nút chỉnh dễ thấy nhất, dung lượng 5% và mức quét 25%, rồi chỉ sang hai dòng mô phỏng trên màn hình. Với cụm 017, dùng two-hit bớt hơn 77 lần phải lấy dữ liệu phía sau trên mỗi nghìn yêu cầu. Sang cụm 052 thì dấu đổi chiều: two-hit thêm hơn 56 lần. Nếu xem đủ ba mức dung lượng và bốn mức quét, cả mười hai ô của 017 đều có lợi cho two-hit, còn mười hai ô của 052 đều có lợi cho LRU.

Ở đây con số 56 khác với 23 mình vừa thấy trên PostgreSQL. Mô phỏng dùng đoạn dữ liệu dài hơn, ngân sách byte tuyệt đối cũng khác và số đọc là số mô hình tính ra. Hai phép thử cùng chỉ một chiều ở cụm 052. Với 017, lời hứa hẹn của mô phỏng đáng kiểm tra tiếp trên database thật.

## 13. HTTP latency varied across runs

**Công · 12:56–14:00**

Tới đây mình mới quay lại chuyện người dùng có cảm thấy web nhanh hơn hay không. Nhóm bấm giờ từ phía gửi HTTP. p95 là mốc mà khoảng 95 trong 100 yêu cầu thành công có thời gian phản hồi bằng hoặc thấp hơn nó. Mình đo riêng từng lượt chạy rồi so hai chính sách trong từng cặp. Cách đó giữ được chuyện có một lượt máy chạy thoáng, lượt khác máy lại bận hơn đôi chút.

Mọi người nhìn lượt đầu với lượt thứ ba nhé. Hai cột nằm hẳn về hai phía của vạch số không. Có cặp two-hit nhanh hơn khoảng 0,18 mili giây. Cũng có cặp nó chậm hơn khoảng 0,42 mili giây. Chênh ở giữa năm cặp sát số không. Vậy nên nhóm có thể nói chắc bên nào gửi nhiều SELECT hơn trong phép thử này, còn nếu phải hứa với người dùng rằng đổi chính sách thì trang sẽ nhanh lên, năm lần đo này chưa đủ để mình hứa điều đó.

## 14. Remembering keys takes space

**Công · 14:00–15:08**

Hồi nãy trên cái kệ chỉ có hai món, tụi mình đã tạm cho two-hit một mẩu giấy để ghi mã. Giờ mình tính tiền mẩu giấy ấy. Tổng ngân sách của mỗi bên trong cấu hình database là 360.473 byte. LRU có thể dùng phần ngân sách đó cho các mục đang lưu. Với two-hit, nhóm dành khoảng một phần mười cho các dấu ghi rằng một mã vừa được hỏi. Chỉ cần giữ mã, mỗi dấu nhẹ hơn một sản phẩm đầy đủ, nhưng cộng nhiều dấu lại vẫn chiếm chỗ.

Ở cuối lượt chạy, phần mục đang lưu của LRU chiếm 359.538 byte. Với two-hit, phần ấy còn 323.487 byte và bảng dấu dùng thêm 36.009 byte. Đó là một lý do tụi mình giữ tổng byte bằng nhau từ đầu. Nếu tặng riêng một bảng dấu ở ngoài ngân sách, câu hỏi thành ra khác. Các số trên là cách nhóm tính dung lượng trong cache, còn lượng RAM hệ điều hành cấp cho cả chương trình là phép đo khác.

## 15. One run, two counting boundaries

**Hậu · 15:08–16:15**

Hậu mở một chi tiết cho ai muốn lần ngược từ kết quả về nhật ký. Ở lượt two-hit cuối cùng của cụm 052, log ghi 9.452 lần trượt trên 12.000 yêu cầu. Nhưng quay lại trang kết quả mình vừa xem thì tử số là 7.821, mẫu số là 10.000. Nếu hai bạn trong nhóm lấy số từ hai chỗ đó rồi so thẳng với nhau, nhìn qua tưởng như lệch cả nghìn truy vấn. Lý do nằm ở hai nghìn yêu cầu đầu dùng làm nóng. Trừ phần này đi là so được cùng đoạn.

Ngoài việc kiểm tra lại ranh giới thời gian, nhóm còn chạy lại bộ thí nghiệm trên máy thứ hai. Hai bên khớp ở các quyết định trúng hay trượt cache, số lần đọc và mốc phục hồi. Còn số mili giây thì phụ thuộc máy, vì vậy nhóm giữ riêng các lần đo độ trễ. Trong phần ghi chú có đường dẫn tới đúng nhật ký và bảng đối chiếu để mọi người mở lại.

## 16. For cluster052, we would keep LRU

**Thịnh · 16:15–17:30**

Quay lại lúc mình đứng trước chiếc kệ. Với chuỗi X, Y, rồi A, B, chờ đến lần xem thứ hai giúp mình giữ đúng hai chiếc áo khách sắp hỏi. Còn nếu nhiều khách ghé lại một món mới chỉ để xem lần thứ hai, việc chờ đấy có thể buộc mình xuống kho thêm lần nữa. Trước khi đo, cả hai chuyện đều có lý. Sau khi đo trên cụm 052, mình có một lựa chọn cụ thể: nếu mục tiêu là giảm truy vấn vào PostgreSQL ở cấu hình này, tụi mình giữ LRU. Nó đọc ít hơn và cũng quay lại mức phục vụ cũ sớm hơn.

Với cụm 017, mình sẽ dành lần thử database tiếp theo cho two-hit, vì kết quả mô phỏng ở cụm đó đều nghiêng về nó. Nếu một hôm phải chọn chính sách cho một cửa hàng khác, thứ mình muốn xin đầu tiên là lịch sử khách đã xem hàng như thế nào. Có chuỗi truy cập đó rồi, mình mới trả lời được có đáng chờ lần xem thứ hai hay không. Cảm ơn thầy cô và các bạn đã lắng nghe.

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
