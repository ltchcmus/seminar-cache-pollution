# Video script — Vietnamese narration + evidence slots
## A. Intro clip: approximately 75 seconds (read aloud and time; shorten if needed)
**0–9s.** "Một website thường dùng cache để giảm số lần đọc database. Khi một sản phẩm được xem nhiều lần, cache có thể trả kết quả nhanh mà không cần truy vấn lại."

**9–20s.** "Nhưng bộ nhớ cache có giới hạn. Nếu nhiều sản phẩm chỉ được xem đúng một lần mà vẫn được cache, chúng có thể chiếm chỗ của các sản phẩm thường xuyên được truy cập. Hiện tượng này gọi là cache pollution."

**20–30s.** "Khi khách quay lại sản phẩm phổ biến, dữ liệu có thể đã bị loại khỏi cache. Website lại phải đọc từ database. Cache nhiều hơn chưa chắc hiệu quả hơn."

**30–43s.** "Nhóm so sánh LRU thông thường, cache mọi lần miss, với LRU có two-hit admission. Sau lần miss đầu tiên hoàn tất, phương án mới chỉ lưu dấu của key trong một vùng ghost giới hạn, không lưu nội dung."

**43–55s.** "Nếu key được truy cập lại khi dấu đó còn tồn tại, lần miss thứ hai mới đưa dữ liệu vào cache. Chỉ những lần truy cập sau, nếu dữ liệu còn trong cache, mới có thể hit."

**55–65s.** "Hai phương án có cùng tổng ngân sách bộ nhớ logic. Two-hit phải dành chỗ cho ghost, nên có thể bỏ lỡ lượt hit hoặc chứa ít dữ liệu hơn."

**65–75s.** "Vậy lợi ích thực sự là bao nhiêu? Nhóm phát lại dữ liệu truy cập thật của Twitter, đo tải database, độ trễ p95 và khả năng phục hồi sau scan. Kết quả sẽ được quyết định bằng phép đo."

Caption toàn clip: Minh họa cơ chế — không phải kết quả đo. Nếu narration quá dài, rút bớt chữ hoặc điều chỉnh clip trong 60–90s; không vượt tổng video chính thức 8 phút.

## B. Full talk ~7:30 (not yet final; fill only from H2)
| Time | Speaker | Narration / evidence |
|---|---|---|
| 0:00–1:25 | Thịnh | Nêu RQ và title; intro A (rút 10s nếu cần). "Nhóm muốn biết chi phí của việc cache mọi miss ở cùng ngân sách, không phải tăng dung lượng cache." |
| 1:25–3:05 | Công | Trình bày kiến trúc: trace → simulator và HTTP → cache-aside → PostgreSQL; baseline và change dùng cùng resident LRU, budget tổng bằng nhau. Ghost reserve 10%; chi phí byte logic, không đồng nhất RSS; LFU chỉ đối chứng. Dữ liệu thật, payload 1024 B, phase warmup/pre/scan/post, serial; nêu lý do. Dùng sơ đồ, code thật nếu có. |
| 3:05–4:15 | Hậu | "Mình clone commit [SHA], chạy [actual command]." Chèn màn hình thật, show unit/integration counts thực tế, PostgreSQL và query counters, workload checksum và parity; nêu một finding có evidence nếu có. Không nói PASS nếu test chưa chạy. |
| 4:15–5:10 | Thịnh | Dataset: cluster52 và cluster17, scope từ manifest. "Mỗi condition chạy [actual n] lần; báo median và [spread]." Mô tả scan injection, budget, cùng điều kiện. |
| 5:10–6:35 | Thịnh | Show actual plots. "Ở condition chính [scope], LRU [A] SELECTs/1.000 và two-hit [B], chênh [delta, unit], median [spread]. p95 [A/B ms, spread]. Recovery [actual requests or censored]. Khi không có scan [effect], và ở [condition] phương án có thể kém hơn/không khác biệt [evidence]." Nếu không có DB, nói rõ và chỉ trình bày modeled reads; không đọc số giả. |
| 6:35–7:30 | Công + Thịnh | Công: giải thích nguyên nhân dựa trên observed evidence; Thịnh: khuyến nghị khi dùng/không dùng, giới hạn read-only, serial, sample ngắn, fixed payload; repo và one-command reproduction thật. |

Tổng mục tiêu 7:30, còn buffer 30s. Brief gốc live 10 phút + 5 Q&A; bản mở rộng 20 phút chỉ khi thầy xác nhận. Hậu và Công cần tự trình bày phần của mình. Không dùng giọng AI mạo danh. Nếu clip AI dùng voiceover trung tính, Thịnh vẫn phải thực sự trình bày phần nghiên cứu.

## C. Result fill sheet (do not publish unfilled)
Headline claim ID: ___; layer: ___; scenario: ___; A/B median: ___; spread: ___; paired delta: ___; actual repeats: ___; evidence paths: ___; figure: ___; reviewer Hậu/Công: ___. Same for p95, recovery, memory, limitation. Update recording, slide and FB when evidence changes. No fictional results.
