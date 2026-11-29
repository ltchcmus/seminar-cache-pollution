# Cache Pollution — Bản thuyết trình dài

**Thời lượng dự kiến:** 17 phút 53 giây, gồm phần dự đoán và demo. Các mốc dưới đây dùng để tập nói; nhóm có thể đổi người trình bày.

## 01. A second look at cache pollution

**Thịnh · 0:00–0:57**

Bạn vừa xem một chiếc áo, rồi quay lại xem lần nữa. Trong lúc đó, trang đã quét qua cả loạt sản phẩm khác. Liệu chiếc áo còn trong bộ nhớ đệm không? Nhóm mình thử một quy tắc khá đơn giản: chờ đến lần được hỏi thứ hai mới lưu dữ liệu. Câu hỏi là liệu cách này có giảm số lần xuống cơ sở dữ liệu và giúp cache phục hồi sớm hơn hay không.

Trong ví dụ này, cứ gọi chiếc áo là A. X, Y, Z là ba sản phẩm chỉ được hỏi một lần trong lượt quét. Mời mọi người hình dung mình có một kệ hàng nhỏ ngay tại quầy. Nếu cứ lấy một món từ kho lên là đặt luôn vào kệ, các món khách hay mua có thể bị đẩy ra. Nhưng nếu đợi khách hỏi đến lần thứ hai mới đặt lên kệ, mình cũng phải đi vào kho thêm lần nữa. Hai chi phí này sẽ xuất hiện suốt bài. Trước khi xem số liệu, mọi người thử chọn cách mình nghĩ sẽ ít tốn công hơn.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/F4_SCIENTIFIC_ANALYSIS.md)

## 02. Three places a key can be

**Công · 0:57–1:56**

Mình phân biệt ba chỗ có thể gặp A. Trong cơ sở dữ liệu có đầy đủ nội dung của A. Trong phần lưu dữ liệu của cache, có A thì trả lời được ngay. Còn bảng dấu chỉ nhớ rằng A vừa được hỏi. Tìm thấy dấu vẫn phải xuống cơ sở dữ liệu để lấy nội dung.

Nhìn vào ba dòng trên màn hình. Giả sử khách hỏi giá chiếc áo. Dòng thứ nhất có giá để trả lời. Dòng thứ hai chỉ có mã sản phẩm, nên dù biết khách từng xem chiếc áo này, hệ thống vẫn chưa biết giá. Dòng cuối cùng là nơi lấy dữ liệu khi cache không trả lời được. Một câu hỏi nhanh: tìm được mã A trong bảng dấu có được tính là cache hit không? [Dừng 4 giây.] Câu trả lời là không. Chỉ khi nào cache trả được nội dung mà không cần truy vấn, ta mới ghi nhận một lần hit. Phân biệt chỗ này thì ví dụ tiếp theo rất dễ theo dõi.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/F4_SCIENTIFIC_ANALYSIS.md)

## 03. When does A become a hit?

**Công · 1:56–3:04**

Thử hỏi A ba lần liên tiếp, bắt đầu từ cache trống. LRU đọc A ở lần đầu rồi lưu ngay, nên hai lần sau đều trúng. Với Two-hit, lần đầu chỉ ghi dấu. Lần hai thấy dấu, vẫn phải đọc A rồi mới lưu. Đến lần ba mới trúng, với điều kiện A chưa bị đẩy ra.

[Chỉ lần lượt vào từng cột.] Lúc đầu hai bên đều chưa có A. Sau lần đọc đầu tiên, điều khác nhau là LRU giữ nội dung, còn Two-hit giữ mã. Trước khi nhìn cột thứ hai, hãy thử đếm số lần truy vấn đến hết cột này. [Chờ 5 giây.] LRU chỉ truy vấn một lần. Two-hit truy vấn hai lần. Đến cột thứ ba, cả hai mới trả được ngay. Bây giờ thay A bằng X và chỉ hỏi X một lần. Cả hai đều phải đọc X, nhưng chỉ LRU cho nội dung của X vào phần chứa dữ liệu. Đó là tình huống mà bộ lọc có thể bảo vệ chỗ của những sản phẩm khác.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/F4_SCIENTIFIC_ANALYSIS.md)

## 04. The price of remembering A

**Công · 3:04–4:08**

Để so công bằng, hai chính sách có cùng tổng số byte. LRU dùng hết cho các mục đang lưu. Two-hit dành mười phần trăm để ghi dấu, nên phần chứa nội dung chỉ còn khoảng chín mươi phần trăm. Trong cấu hình PostgreSQL, bảng dấu được dành 36.047 byte. Đó là ngân sách logic, không phải mức tăng RAM của cả tiến trình.

Đây là một đánh đổi ngay cả khi chưa có quét. Bảng dấu giúp phân biệt món chỉ xem một lần với món vừa được hỏi lại. Nhưng càng dành chỗ cho dấu thì càng ít chỗ cho nội dung thật. Trong phép đo này, nhóm giữ nguyên tỷ lệ mười phần trăm ở mọi cặp. Vì vậy, khi thấy chính sách này tốt hơn hoặc kém hơn, ta đang nhìn hiệu ứng của cả quy tắc nhận dữ liệu lẫn cách chia bộ nhớ. Muốn biết riêng tỷ lệ năm hay mười lăm phần trăm sẽ ra sao, phải làm thêm một thí nghiệm. [Chỉ hai phần của thanh ngân sách trước khi chuyển sang cách đo.]

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/F4_SCIENTIFIC_ANALYSIS.md)

## 05. What does a fair scan test look like?

**Hậu · 4:08–5:07**

Từ ví dụ chiếc áo, mình chuyển sang phép đo thật. Nhóm giữ nguyên thứ tự truy cập và dung lượng ở mỗi cặp so sánh. Chỉ trong pha quét, một phần request được thay bằng những khóa xuất hiện đúng một lần. Phần sau quét vẫn giống nhau, để hai chính sách có cơ hội phục hồi trên cùng một chuỗi.

[Đi dọc bốn pha.] Pha đầu làm nóng cache. Trạng thái được giữ lại, nhưng số lượt ở pha này không đưa vào kết quả chính. Pha trước quét cho mình biết hệ thống đang hoạt động thế nào. Pha quét tạo nhiễu, còn pha sau quét cho thấy dấu vết của nhiễu kéo dài bao lâu. Nếu mức quét là hai mươi lăm phần trăm, ta thay một phần tư yêu cầu của riêng pha quét. Số yêu cầu không tăng. Đây cũng là lý do không nên diễn giải phép thử thành một đợt tăng lưu lượng đồng thời. Muốn đo tải dồn dập theo thời gian, ta phải điều khiển tốc độ đến hoặc mức đồng thời.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/F3_EXECUTION_REPORT.md)

## 06. Two views of the same policy

**Hậu · 5:07–6:15**

Nhóm lấy dữ liệu truy cập từ hai cụm cache của Twitter. Mô phỏng thử nhiều dung lượng, nhiều mức quét và thêm LFU để đối chiếu. Phần PostgreSQL thu hẹp còn cụm 052, dung lượng năm phần trăm, với hai mức quét. Mỗi điều kiện lặp năm lần. Tổng cộng có 360 lượt mô phỏng và 20 lượt chạy trên cơ sở dữ liệu.

Phần mô phỏng trả lời câu hỏi về hành vi: nếu phát lại đúng chuỗi này, có bao nhiêu lần cache không đáp ứng được? Còn phần PostgreSQL đi qua dịch vụ HTTP thật, lấy dữ liệu bằng câu SELECT thật và đo độ trễ từ phía client. Hai lớp dùng cùng quy tắc cache nhưng độ dài đoạn dữ liệu khác nhau. Mỗi lượt mô phỏng có sáu mươi nghìn yêu cầu; mỗi lượt PostgreSQL có mười hai nghìn. Vì vậy, ta so chiều thay đổi giữa hai chính sách, còn đối chiếu từng quyết định thì phải dùng đúng cùng đoạn đầu vào. [Cho khán giả vài giây đọc hai cột.]

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/F3_OFFICIAL_VERIFICATION_REPORT.md)

## 07. How we measured recovery

**Hậu · 6:15–7:23**

Sau pha quét, nhóm chia request thành các cửa sổ bằng nhau. Trong mỗi cửa sổ, so tỷ lệ hit với chính sách đó ở cửa sổ tương ứng của lần chạy không quét. Ba cửa sổ liên tiếp đạt ít nhất chín mươi lăm phần trăm mức đối chứng thì mới tính là phục hồi. Đơn vị là số request sau quét.

Ví dụ trong PostgreSQL, mỗi cửa sổ có hai trăm yêu cầu. Nếu ba cửa sổ đầu tiên đều đạt, ta công bố phục hồi ở mốc sáu trăm. Nếu cửa sổ thứ hai hụt, chuỗi liên tiếp bị ngắt và ta phải đếm lại từ cửa sổ đạt kế tiếp. [Chỉ chuỗi minh họa và dành 5 giây để lớp thử đếm.] Trong hàng ví dụ, ba cửa sổ liên tiếp đầu tiên là ba, bốn, năm, nên kết quả là một nghìn yêu cầu. Đây là ví dụ để đọc thước đo. Với dữ liệu thật, nhóm lặp phép tính cho đúng chính sách, dung lượng và lần chạy tương ứng. Nếu hết pha sau quét mà chưa đạt, lượt đó được ghi nhận là chưa phục hồi trong thời hạn quan sát.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/F4_SCIENTIFIC_ANALYSIS.md)

## 08. Which policy will read less?

**Thịnh · 7:23–8:15**

Trước khi mở kết quả, mọi người thử chọn một bên. Ở cụm 052, nếu một phần tư yêu cầu trong pha quét là khóa chỉ xuất hiện một lần, mình nên dùng LRU hay Two-hit để giảm truy vấn? Hãy nhớ cả hai yếu tố: lọc khóa dùng một lần có lợi, còn lần đọc thứ hai và bảng dấu đều có chi phí.

[Mời giơ tay cho từng lựa chọn, dành 10 giây.] Nếu chọn Two-hit, lý do khá thuyết phục: các sản phẩm X, Y, Z sẽ khó chiếm hết chỗ của A. Nếu chọn LRU, bạn có thể đang nghĩ đến cái giá ở lần truy cập thứ hai, hoặc việc Two-hit có ít chỗ chứa nội dung hơn. Cả hai cách lập luận đều hợp lý. Để phân xử, mình sẽ xem số lần đọc thực tế trên một nghìn yêu cầu, ở cả điều kiện có quét và điều kiện đối chứng.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/PRESENTATION_NUMBERS.md)

## 09. Two-hit made more database reads

**Thịnh · 8:15–9:25**

Nhìn cặp hai mươi lăm phần trăm. LRU cần 758,8 lượt SELECT trên một nghìn yêu cầu. Two-hit cần 782,1. Chênh lệch là 23,3 lượt, tức tăng 3,07 phần trăm. Cả năm lần lặp đều cho cùng số đếm. Ở mức không thêm quét, Two-hit cũng đã đọc nhiều hơn LRU.

Ở mỗi mức quét, cột thấp hơn là chính sách ít truy vấn hơn. Bây giờ nhìn hai cột cùng màu để xem mỗi chính sách thay đổi thế nào khi có thêm quét. Ở điều kiện ban đầu, LRU là 738 còn Two-hit là 768,1. Có quét, cả hai cùng tăng, nhưng khoảng cách giữa hai bên thu hẹp. Nếu chỉ nhìn mức tăng từ điểm xuất phát riêng, ta có thể thấy Two-hit chịu ảnh hưởng của scan ít hơn rồi kết luận vội rằng nó thắng. Nếu mục tiêu thật sự là giảm tổng số truy vấn gửi xuống cơ sở dữ liệu, hai số cần so là 758,8 và 782,1. Kết luận ở cấu hình này nghiêng về LRU.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/PRESENTATION_NUMBERS.md)

## 10. Most of the gap came after the scan

**Thịnh · 9:25–10:34**

Trong một lượt chạy có quét, Two-hit đọc nhiều hơn 233 lần trên mười nghìn yêu cầu được tính điểm. Bóc ra theo pha sẽ thấy: trước quét ít hơn bốn, trong lúc quét nhiều hơn mười một, còn sau quét nhiều hơn tới 226. Phần lớn chênh lệch đến khi lượt quét đã kết thúc.

Đây là chỗ ví dụ chiếc áo quay trở lại. Khi khách truy cập sau pha quét, trạng thái cache đã khác nhau, dù hai chính sách nhận cùng chuỗi yêu cầu. Nhìn cột cuối: âm bốn cộng mười một cộng hai trăm hai mươi sáu bằng hai trăm ba mươi ba. Chia cho mười nghìn yêu cầu rồi quy về một nghìn, ta được đúng 23,3 ở trang trước. [Dừng để lớp tự nối hai đơn vị.] Các số theo pha cho thấy khi nào khác biệt xảy ra. Chúng chưa đủ để quy toàn bộ 226 lượt cho riêng bảng dấu hay riêng quy tắc hai lần chạm. Muốn tách hai nguyên nhân, phải thay từng yếu tố trong những lần chạy riêng.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/F4_SCIENTIFIC_ANALYSIS.md)

## 11. The read effect flips between traces

**Thịnh · 10:34–11:49**

Mỗi ô ở đây là số lượt đọc mô phỏng của Two-hit trừ LRU, trên một nghìn yêu cầu. Âm nghĩa là Two-hit tốt hơn. Cả mười hai ô của cụm 017 đều âm, còn cả mười hai ô của cụm 052 đều dương. Chỉ đổi trace đã đảo chiều kết quả ở mọi cấu hình dung lượng và scan mà nhóm thử.

[Chỉ cùng một ô ở hai bảng: dung lượng năm phần trăm, quét hai mươi lăm phần trăm.] Cùng cấu hình đó, cụm 017 giảm khoảng 77 lượt đọc mô phỏng trên một nghìn, còn cụm 052 tăng khoảng 56. Đây là phép so tương ứng dễ đọc nhất trên bảng. Nhìn tiếp hàng năm phần trăm ở cụm 052: khi tăng tỷ lệ scan từ không đến năm mươi phần trăm, mức bất lợi của Two-hit nhỏ dần nhưng vẫn dương. Trên cụm 017, ngay cả ô không quét cũng có lợi cho Two-hit. Nói cách khác, biết một hệ thống có scan vẫn chưa đủ. Thứ tự truy cập và việc các khóa có được hỏi lại trong lúc dấu còn hay không cũng quan trọng. Bảng này là mô phỏng; cụm 017 vẫn cần kiểm tra với cơ sở dữ liệu thật.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/PRESENTATION_NUMBERS.md)

## 12. Hot keys survived. Recovery took longer.

**Thịnh · 11:49–13:04**

Ở mức quét hai mươi lăm phần trăm, LRU giữ được sáu trong mười một hot key mà nó đã lưu trước đó. Two-hit giữ được mười một trong mười ba. Nhưng LRU đạt ngưỡng phục hồi sau 800 request, còn Two-hit cần 1.200. Giữ lại tỷ lệ hot key cao hơn không đảm bảo toàn bộ chuỗi sau quét sẽ đạt hit rate đối chứng sớm hơn.

[Chỉ hai mẫu số.] Trước khi quét, hai chính sách đã lưu hai tập khác nhau. Vì vậy 54,55 và 84,62 phần trăm mô tả phần còn lại của từng tập ban đầu. Đây là ảnh chụp đúng thời điểm kết thúc quét. Còn phục hồi là một câu hỏi theo thời gian: toàn bộ yêu cầu sau đó có được phục vụ từ cache với tỷ lệ đủ gần đối chứng trong ba cửa sổ liên tiếp hay chưa? Hai phép đo có thể đi khác chiều mà hoàn toàn nhất quán. Trong điều kiện không thêm quét, cả hai đạt mốc sớm nhất là sáu trăm request. Với quét, cả năm lần lặp của mỗi chính sách đều phục hồi, nên không cần suy đoán thay cho những lượt thiếu dữ liệu.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/F4_SCIENTIFIC_ANALYSIS.md)

## 13. What did the policy cost?

**Công · 13:04–14:14**

Ở mức quét hai mươi lăm phần trăm, trung vị chênh lệch p95 theo cặp gần bằng không. Có lần Two-hit nhanh hơn, có lần chậm hơn. Về bộ nhớ, lúc kết thúc Two-hit dùng khoảng 323 nghìn byte cho dữ liệu đang lưu và 36 nghìn byte cho dấu khóa. Hai con số này cùng nằm trong ngân sách đã ấn định.

P95 là mốc mà chín mươi lăm phần trăm yêu cầu thành công có độ trễ bằng hoặc thấp hơn. Nhóm lấy p95 của từng lần chạy rồi trừ hai chính sách trong cùng cặp. Vì vậy không thể lấy hai trung vị ở hai cột riêng rồi coi hiệu của chúng là trung vị chênh lệch. Khoảng quan sát ở đây từ âm 0,1776 đến dương 0,4186 mili giây. Với năm lần lặp này, mình không có cơ sở nói bên nào luôn thắng về độ trễ. Chênh lệch thông lượng theo cặp cũng có cả hai dấu. Còn về bộ nhớ, cần phân biệt số byte thật sự dùng cho các mục trong mô hình với RAM của toàn tiến trình. Phép đo cho thấy chỗ bị đánh đổi trong cache, chưa tách riêng chi phí của từng cấu trúc quản lý.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/PRESENTATION_NUMBERS.md)

## 14. What reproduced on the second machine?

**Hậu · 14:14–15:16**

Hậu chạy lại toàn bộ ma trận trên một máy khác. Cả hai bộ kết quả đều qua kiểm chứng. Toàn bộ 21,84 triệu quyết định trúng hay trượt đều khớp, cùng số lượt đọc và kết quả phục hồi. Độ trễ và thông lượng thì khác theo máy, nên nhóm giữ riêng năm lần lặp của từng bên.

Mình ghép từng cặp bản ghi theo lớp đo, trace, dung lượng, tỷ lệ scan, chính sách và số lần lặp. Sau khi ghép mới so đúng thứ tự khóa và quyết định cache. Ví dụ, ở cụm 052, mức quét hai mươi lăm phần trăm, LRU trên cả hai máy cùng cho 758,8 SELECT trên một nghìn request. Nhưng trung vị p95 của LRU ở máy Thịnh xấp xỉ 6,96 mili giây, còn ở máy Hậu là 4,35. Số đếm giống nhau trong khi đồng hồ khác nhau là chuyện có thể xảy ra. Hai máy khác cấu hình, và các yếu tố như lập lịch hay nguồn điện cũng có thể góp phần. Dữ liệu hiện có không đủ để tách nguyên nhân nào chiếm bao nhiêu.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/CROSS_MACHINE_COMPARISON.md)

## 15. Demo: read the final run receipt

**Hậu · 15:16–16:52**

Đây là các trường trích từ dòng cuối trong nhật ký chạy thật. Mã lượt cho biết đúng cụm, dung lượng, mức scan, chính sách và lần lặp. Lượt này có mười hai nghìn request tính cả warmup. Còn bảng kết quả chính dùng mười nghìn request sau warmup. Khi so một con số với log, nhớ kiểm tra mẫu số trước.

[Mở liên kết Execution log. Tìm nguyên văn mã lượt đang hiện trên màn hình. Dành khoảng 20 giây để lớp tìm ba thông tin: chính sách, lần lặp, và số yêu cầu.] Phần đuôi run năm là lần lặp thứ năm. Con số 9.452 lần miss thuộc toàn bộ mười hai nghìn request. Không thể lấy thẳng số đó chia cho mười nghìn rồi so với biểu đồ. [Mở liên kết Measured result, tìm OBS00130 và OBS00131. Dừng khoảng 15 giây.] Sau warmup, số SELECT của Two-hit là 7.821 trên mười nghìn request, tức 782,1 trên một nghìn. Chỉ bằng việc đọc đúng phạm vi, mình đi được từ nhật ký đến con số trên slide. Nếu không có mạng, hai dòng số liệu ngay trên màn hình vẫn đủ để làm bài kiểm tra mẫu số này.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/execution.txt)

## 16. Which policy would we deploy?

**Thịnh · 16:52–17:53**

Nếu ưu tiên giảm truy vấn trên cấu hình PostgreSQL đã đo, nhóm mình chọn LRU. Nếu workload giống cụm 017, Two-hit đáng để thử với cơ sở dữ liệu thật. Quay lại chiếc áo A: biết nó sống sót qua lượt quét là một tín hiệu tốt, nhưng mình vẫn cần đếm tổng số lần xuống kho trước khi chọn cách vận hành.

Nếu có ai hỏi có nên bật Two-hit cho mọi dịch vụ hay không, câu trả lời thực tế của nhóm là bắt đầu bằng trace của chính dịch vụ đó. Chọn trước chỉ số quan trọng nhất: số truy vấn, khả năng giữ hot key, hay số request cần để phục hồi. Sau đó so hai chính sách với cùng ngân sách và cùng thứ tự truy cập. Kết quả hôm nay cho ba bài học: lợi ích có thể đảo chiều theo trace; giữ được nhiều hot key vẫn có thể đi cùng phục hồi chậm hơn; p95 cần đọc theo từng cặp lặp. Bước thử tiếp theo hợp lý là giữ nguyên dữ liệu nhưng thay đổi tốc độ đến của request để trả lời phần tải dồn dập của câu hỏi ban đầu. Cảm ơn mọi người.

[Đối chiếu số liệu](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/OFFICIAL_RESULTS_INDEX.md)
