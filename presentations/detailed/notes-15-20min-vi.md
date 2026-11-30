# Cache Pollution — Bản thuyết trình dài

**Thời lượng dự kiến:** 17 phút 53 giây, gồm phần dự đoán và demo. Các mốc dưới đây dùng để tập nói; nhóm có thể đổi người trình bày.

## 01. A second look at cache pollution

**Thịnh · 0:00–0:57**

Giả sử mình đang xem một chiếc áo trên web. Mình bấm sang trang khác một lát, rồi quay lại xem giá. Mới xem cách đây vài giây, chắc giá áo vẫn còn trong cache chứ?

Cũng chưa chắc. Đúng lúc đó, hệ thống có thể vừa quét qua cả danh mục. Mỗi sản phẩm được đọc lên một lần rồi thôi. Nếu món nào vừa đọc lên cũng được lưu, đến lúc mình quay lại thì mấy món vừa quét có khi đã chiếm mất chỗ của chiếc áo.

Trong bài này, tụi mình gọi chiếc áo là A. Có hai cách xử lý A: lưu ngay lần đầu, hoặc đợi đến lần thứ hai có người hỏi mới lưu. Công sẽ đi thử cả hai cách với đúng chiếc áo này.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/F4_SCIENTIFIC_ANALYSIS.md)

## 02. Three places a key can be

**Công · 0:57–1:56**

Khách vừa bấm xem giá áo A. Để trả lời được, server cần biết giá của A. Nếu trong cache đã có cả mã áo lẫn thông tin sản phẩm, server lấy ra trả ngay. Đó là một lần *hit*.

Có một chỗ dễ nhầm ở dòng giữa. Trong bảng dấu cũng có thể có chữ A, nhưng mở ra chỉ biết “à, mã này vừa có người hỏi”. Giá bao nhiêu thì bảng này chịu. Server vẫn phải xuống PostgreSQL lấy giá. Lượt đó vẫn tính là *miss*, dù đã tìm thấy mã A.

Vậy lúc xem bảng tiếp theo, mọi người cứ đếm xem có bao nhiêu lần server thực sự phải xuống database. Chỉ cần đếm đúng mấy lượt đó là hiểu sự khác nhau giữa hai cách lưu.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/F4_SCIENTIFIC_ANALYSIS.md)

## 03. When does A become a hit?

**Công · 1:56–3:04**

Giờ cache đang trống, ba người lần lượt bấm vào cùng chiếc áo A. Nhìn hàng LRU trước nhé. Người đầu tiên phải chờ đọc database. Đọc xong, server giữ lại thông tin áo. Hai người sau xem được ngay. Vậy cả ba người chỉ làm phát sinh một truy vấn.

Xuống hàng Two-hit. Người đầu tiên cũng phải chờ, nhưng sau đó cache chỉ giữ lại dấu A. Theo mọi người, người thứ hai có xem được ngay không?

*[Chờ lớp trả lời rồi chỉ vào ô giữa.]*

Vẫn phải chờ. Chính lần đọc thứ hai này mới đưa thông tin áo vào cache. Người thứ ba mới được hưởng lợi. Thành ra nếu A được hỏi liên tục, Two-hit đã tốn thêm một lần đọc. Nhưng với sản phẩm X chỉ có đúng một người xem, việc giữ lại mỗi cái mã lại tiết kiệm được khá nhiều chỗ.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/F4_SCIENTIFIC_ANALYSIS.md)

## 04. The price of remembering A

**Công · 3:04–4:08**

Nhìn hai thanh này, mọi người sẽ thấy chúng dài bằng nhau. Đó là điều tụi mình cố tình giữ cố định. Nếu cấp thêm bộ nhớ cho Two-hit để nó ghi dấu thì sau này rất khó biết nó thắng nhờ cách lưu hay chỉ vì có nhiều chỗ hơn.

LRU có thể dùng cả thanh để giữ các mục trong cache. Với Two-hit, phần màu cam bên phải dành cho các mã như A hay X. Riêng cấu hình chạy PostgreSQL, phần đó là khoảng 36 nghìn byte trên tổng số khoảng 360 nghìn. Tức là ngay từ đầu, Two-hit đã có ít chỗ để giữ nội dung sản phẩm hơn.

Con số này tính theo cách benchmark quy đổi mỗi mục ra byte. Nếu mở Task Manager xem RAM của cả chương trình thì đó lại là một phép đo khác. Hậu sẽ nói tiếp về cách nhóm đem hai chính sách này ra thử.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/F4_SCIENTIFIC_ANALYSIS.md)

## 05. What does a fair scan test look like?

**Hậu · 4:08–5:07**

Để xem lượt quét ảnh hưởng đến A thế nào, tụi mình cần biết nếu không quét thì chuyện gì sẽ xảy ra. Thế nên với mỗi chính sách, nhóm giữ một lần chạy đối chứng ở mức quét bằng không.

Mọi người đi từ trái sang phải trên slide nhé. Đoạn đầu để cache có thời gian tích lũy dữ liệu. Tụi mình giữ lại dữ liệu đó nhưng bỏ số lượt khởi động ra khỏi kết quả. Đến đoạn màu cam, nếu chọn mức 25%, cứ tính trên cả đoạn thì một phần tư số yêu cầu được thay bằng các mã chỉ xuất hiện đúng một lần. Sang đoạn cuối, hai bên lại nhận đúng cùng một chuỗi truy cập.

Số yêu cầu không tăng lên khi quét. Khách nào đến trước vẫn được phục vụ trước, từng người một. Thành ra bài này đo được tác động của việc quét nhiều khóa lạ. Còn lúc cả trăm khách cùng ập vào web thì tụi mình chưa thử.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/F3_EXECUTION_REPORT.md)

## 06. Two views of the same policy

**Hậu · 5:07–6:15**

Ở cột bên trái, tụi mình phát lại dữ liệu truy cập của hai cụm cache Twitter, gọi tắt là cụm 017 và cụm 052. Mô phỏng khá tiện: mình có thể đổi dung lượng, đổi mức quét, rồi đếm bao nhiêu lần phải tìm dữ liệu ở phía sau cache. Nhóm thử cả LFU ở phần này để có thêm mốc so sánh.

Cột bên phải nhỏ hơn nhưng mỗi yêu cầu đi hết một vòng thật: từ client, qua dịch vụ HTTP, rồi xuống PostgreSQL nếu cache miss. Nhờ vậy nhóm mới có số lệnh SELECT thực tế và thời gian khách phải chờ. Phần này dùng cụm 052 ở dung lượng 5%, chạy cả trường hợp không thêm quét và trường hợp quét 25%.

Mỗi cấu hình đều lặp năm lần. Hai cột cộng lại là 380 lượt chạy. Lát nữa khi xem biểu đồ, nhớ nhìn tên cột: một bên là số đọc mô phỏng, một bên là truy vấn đã chạy trên database.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/F3_OFFICIAL_VERIFICATION_REPORT.md)

## 07. How we measured recovery

**Hậu · 6:15–7:23**

Quét xong chưa chắc cache đã hoạt động như cũ. Vậy phải đợi đến lúc nào mới gọi là “hồi phục”? Nhóm lấy chính lần chạy không thêm quét làm mốc. Ví dụ đang xét LRU, mình so LRU sau quét với LRU ở đúng đoạn tương ứng của lần đối chứng.

Ở PostgreSQL, nhóm cứ gom 200 yêu cầu thành một cửa sổ. Muốn đánh dấu “đạt”, tỷ lệ hit của cửa sổ đó phải bằng ít nhất 95% mức đối chứng. Mình còn đòi hỏi ba cửa sổ đạt liên tiếp, để một đoạn tình cờ chạy tốt không làm mình kết luận quá sớm.

*[Chỉ hàng Yes, No, Yes, Yes, Yes.]* Với hàng này, mọi người sẽ dừng ở ô nào? Ô thứ hai hụt nên phải đếm lại. Đến hết ô thứ năm mới đủ ba lần liên tiếp. Năm lần hai trăm là một nghìn yêu cầu sau quét. Đây là cách đọc ví dụ; lát nữa Thịnh sẽ đưa số đo thật.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/F4_SCIENTIFIC_ANALYSIS.md)

## 08. Which policy will read less?

**Thịnh · 7:23–8:15**

Giờ mọi người đã biết luật chơi. Giả sử mình phụ trách trang bán áo lúc nãy, và điều mình quan tâm nhất là database phải làm bao nhiêu việc. Với cụm 052, khi một phần tư lượt truy cập trong pha quét chỉ hỏi những món dùng đúng một lần, mọi người sẽ chọn bên nào?

*[Cho lớp chọn LRU hoặc Two-hit. Nếu có thời gian, mời một bạn nói lý do.]*

Chọn Two-hit thì mình đang trông chờ nó giữ được A khi X, Y, Z đi qua. Chọn LRU thì mình đang đặt cược rằng lần đọc thêm để đưa A vào cache sẽ khá đắt. Giờ mình xem hai lựa chọn đó chênh nhau bao nhiêu truy vấn nhé.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/PRESENTATION_NUMBERS.md)

## 09. Two-hit made more database reads

**Thịnh · 8:15–9:25**

Ở cặp cột bên phải, cứ một nghìn yêu cầu thì LRU cần khoảng 759 lượt đọc, còn Two-hit cần khoảng 782. Tính theo số chưa làm tròn, Two-hit nhiều hơn 23,3 lượt, tức khoảng 3,07%. Cả năm lần chạy đều lặp lại đúng số đếm này.

Có một chi tiết ở cặp bên trái mình thấy hay hơn. Ngay cả khi chưa thêm quét, Two-hit đã cao hơn LRU 30,1 lượt đọc trên một nghìn. Khi thêm quét thì khoảng cách còn 23,3. Vậy nếu hỏi “ai bị ảnh hưởng ít hơn khi thêm quét?”, câu trả lời là Two-hit. Còn nếu mình là người vận hành database và hỏi “cuối cùng ai gửi xuống ít truy vấn hơn?”, lần này LRU vẫn thắng.

Hai câu hỏi nghe gần giống nhau, nhưng nhìn vào biểu đồ thì một câu so hai cột cùng màu, còn câu kia so hai cột đứng cạnh nhau.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/PRESENTATION_NUMBERS.md)

## 10. Most of the gap came after the scan

**Thịnh · 9:25–10:34**

Bây giờ mình thử tìm xem 233 truy vấn dư ra trong một lượt chạy nằm ở đâu. Mẫu số ở slide này là mười nghìn yêu cầu sau khởi động, nên 233 ở đây chính là 23,3 trên một nghìn ở slide vừa rồi.

*[Chỉ cột cuối từ trên xuống.]* Trước lúc quét, Two-hit còn ít hơn bốn truy vấn. Ngay trong lúc quét, nó chỉ nhiều hơn mười một. Chỗ chênh hẳn lên lại là dòng sau quét: thêm 226 truy vấn. Cộng cả ba dòng mới ra 233.

Mình nhấn vào dòng đó vì rất dễ đoán rằng database bận nhất vì mấy món X, Y, Z đang được quét. Nhưng phần lớn khoảng cách giữa hai chính sách lộ ra lúc lượt quét đã xong và khách quay lại xem hàng. Bảng cho mình biết chênh lệch xuất hiện ở đoạn nào. Muốn biết bao nhiêu là do bảng dấu chiếm chỗ thì cần một phép thử khác.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/F4_SCIENTIFIC_ANALYSIS.md)

## 11. The read effect flips between traces

**Thịnh · 10:34–11:49**

Hai bảng này nhìn nhiều số, mình chỉ xin mọi người nhìn một ô ở mỗi bên trước. Hàng 5%, cột quét 25%. Ở cụm 017, Two-hit bớt được khoảng 77 lượt đọc trên mỗi nghìn yêu cầu. Sang đúng vị trí đó ở cụm 052, nó lại tốn thêm khoảng 56 lượt. Cùng dung lượng, cùng mức quét, chỉ đổi chuỗi truy cập mà kết quả đã ngược hẳn.

Giờ nhìn rộng ra cả bảng. Màu xanh và dấu âm có nghĩa là Two-hit đọc ít hơn. Cả mười hai ô bên trái đều như vậy. Bên phải, cả mười hai ô đều mang dấu cộng. Ở cụm 052, tăng mức quét có thể làm khoảng cách hẹp lại, nhưng trong các cấu hình nhóm thử, nó chưa đảo chiều.

Đây đều là số mô phỏng. Nếu một dịch vụ của mình có chuỗi truy cập giống cụm 017, bảng bên trái là lý do tốt để thử Two-hit trên database thật. Chừng đó chưa đủ để hứa với người dùng rằng trang sẽ tải nhanh hơn.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/PRESENTATION_NUMBERS.md)

## 12. Hot keys survived. Recovery took longer.

**Thịnh · 11:49–13:04**

Có bạn có thể hỏi: “Nếu Two-hit đọc nhiều hơn, vậy nó có giữ được món nào đáng giữ không?” Có. Nhìn bên trái: trước khi quét, trong cache của LRU có 11 khóa thuộc nhóm được hỏi nhiều. Quét xong còn 6. Bên Two-hit, trước đó có 13 và giữ được 11. Thành ra hai tỷ lệ 54,55% và 84,62% dùng hai mẫu số khác nhau.

Còn bên phải là chuyện xảy ra sau đó. Nhớ quy tắc ba cửa sổ lúc nãy nhé. LRU đạt ngưỡng ở yêu cầu thứ 800 sau quét. Two-hit phải đến yêu cầu thứ 1.200, tức lâu hơn 400 yêu cầu. Cả năm lần chạy đều đạt ngưỡng.

Một bên là mình mở cache ra xem ngay lúc vừa quét xong: còn những sản phẩm nào? Bên kia là để khách tiếp tục vào xem: mất bao lâu tỷ lệ hit mới về gần mức cũ? Giữ được chiếc áo A rõ ràng có ích cho người hỏi A. Những khách hỏi các món khác vẫn quyết định lúc nào cache phục hồi.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/F4_SCIENTIFIC_ANALYSIS.md)

## 13. What did the policy cost?

**Công · 13:04–14:14**

Đến đây mình biết database nhận thêm truy vấn. Còn người dùng có phải chờ lâu hơn rõ rệt không? Nhóm nhìn vào p95, tức mốc mà 95% yêu cầu thành công mất chừng đó thời gian hoặc ít hơn.

Cách đọc dòng đầu là lấy p95 của Two-hit trừ p95 của LRU trong từng cặp chạy, rồi mới lấy trung vị. Kết quả sát số không. Có cặp Two-hit nhanh hơn khoảng 0,18 mili giây, cũng có cặp chậm hơn khoảng 0,42 mili giây. Với năm cặp như vậy, mình chưa thấy lý do để hứa rằng đổi chính sách sẽ cải thiện độ trễ. Thông lượng cũng dao động theo cả hai chiều.

Hai dòng dưới quay lại chuyện bộ nhớ. Lúc kết thúc, LRU giữ gần 360 nghìn byte dữ liệu và chi phí đi kèm các mục đang lưu. Two-hit giữ khoảng 323 nghìn byte ở phần này, thêm khoảng 36 nghìn byte cho dấu khóa. Phần màu cam mình thấy hồi đầu chính là chỗ đó.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/PRESENTATION_NUMBERS.md)

## 14. What reproduced on the second machine?

**Hậu · 14:14–15:16**

Phần này mình chạy lại trên máy khác với máy của Thịnh. Điều mình muốn kiểm tra trước tiên là cùng một request, cùng trạng thái ban đầu, hai máy có quyết định giống nhau không. Muốn so thì phải ghép đúng trace, đúng chính sách, đúng dung lượng, mức quét và lần lặp. Ghép xong, cả 21,84 triệu quyết định hit hay miss đều khớp. Số lượt đọc và kết quả phục hồi cũng khớp theo.

Nhưng thời gian chờ thì khác. Lấy đúng LRU ở mức quét 25% làm ví dụ: p95 trên máy Thịnh khoảng 6,96 mili giây, còn trên máy mình khoảng 4,35. Hai máy xử lý cùng chuỗi request và phát sinh cùng số truy vấn; tốc độ xử lý mỗi lượt vẫn có thể khác. Vì vậy nhóm để riêng năm lần chạy của từng máy. Từ hai bộ số liệu này, mình chưa chỉ ra được riêng CPU, nguồn điện hay cách hệ điều hành chia thời gian đã góp bao nhiêu vào chênh lệch.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/CROSS_MACHINE_COMPARISON.md)

## 15. Demo: read the final run receipt

**Hậu · 15:16–16:52**

Mọi người thử kiểm tra cùng mình một con số nhé. Trên slide có 9.452 lần miss, trong khi bảng kết quả lại ghi 7.821 lượt SELECT. Cả hai đều nói về lần chạy cuối của Two-hit. Vậy hơn một nghìn lượt chênh đi đâu?

*[Mở “Open execution log”, tìm dòng có “cluster052-db-c05-s25/lru_twohit/run_5”. Cho lớp khoảng 15 giây đọc hai trường requests và misses.]*

Ở đây có 12.000 yêu cầu. Nhật ký ghi từ yêu cầu đầu tiên, kể cả lúc làm nóng cache. Còn kết quả công bố bắt đầu sau 2.000 yêu cầu khởi động. Nhóm giữ lại những gì cache đã học được trong đoạn đó, nhưng bắt đầu đếm số liệu chính từ đoạn tiếp theo.

*[Mở “Open measured result”, tìm OBS00130 và OBS00131.]*

Phần được tính có 7.821 lượt SELECT cho 10.000 yêu cầu. Chia cả hai cho mười, mình ra 782,1 trên một nghìn. Nếu ai muốn kiểm tra lại biểu đồ của nhóm, có thể lần theo đúng hai chỗ này. Nếu mạng chậm, mình vẫn làm được phép tính ngay ở dòng cuối trên slide.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/execution.txt)

## 16. Which policy would we deploy?

**Thịnh · 16:52–17:53**

Quay lại chiếc áo đầu bài: nếu chỉ hỏi “quét xong còn giữ được A không?”, mình dễ nghiêng về Two-hit. Nhưng nếu phải trả chi phí cho mọi truy vấn xuống database trong cấu hình PostgreSQL vừa xem, nhóm mình chọn LRU. Nó cần ít lượt đọc hơn ở cả hai mức quét, và ở mức 25% nó cũng phục hồi sớm hơn.

Còn bảng xanh của cụm 017 là lý do mình không chọn LRU cho mọi dịch vụ. Nếu đem bài này áp dụng vào một website khác, việc đầu tiên mình làm là lấy một đoạn lịch sử truy cập tiêu biểu của chính website đó. Sau đó mới so hai chính sách với cùng dung lượng và đếm thứ mình thực sự cần giảm.

Có một phần trong câu hỏi ban đầu nhóm vẫn muốn thử tiếp: khi nhiều khách cùng vào một lúc, chênh lệch độ trễ có còn nhỏ như vậy không? Phép đo hôm nay là tuần tự, nên nhóm xin dừng kết luận ở đó. Cảm ơn thầy và các bạn.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/OFFICIAL_RESULTS_INDEX.md)
