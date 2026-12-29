# Trợ lý trả lời câu hỏi có dẫn nguồn

Người trình bày: Nguyễn Đức Anh. Mã: `backend/app/modules/rag/` (`pipeline.py`, `llm.py`, `service.py`, `router.py`, `conversations.py`, `suggest.py`). Đọc [rag_truy_hoi.md](rag_truy_hoi.md) trước.

## 1. Ý tưởng

Mô hình ngôn ngữ (LLM) viết trôi chảy nhưng có thể bịa. RAG (sinh câu trả lời có truy hồi) không hỏi thẳng LLM, mà tìm các đoạn học liệu liên quan trước, rồi yêu cầu LLM chỉ trả lời từ các đoạn đó và nêu số của đoạn đã dùng.

```
câu hỏi ──► vector ──┐
        └─► BM25 ────┴─► trộn hạng (RRF) ─► 4 đoạn ─► LLM trả lời ─► lọc câu không căn cứ ─► kiểm tra chủ đề ─► câu trả lời + nguồn
```

LLM chạy trên chính máy chủ qua Ollama, nên câu hỏi và học liệu không gửi ra ngoài.

## 2. Các bước

1. **Lọc quyền.** Tính tập phiên bản người hỏi được xem. Mọi bước sau chỉ tìm trong tập này.
2. **Truy hồi.** Lấy 50 đoạn gần nghĩa nhất (vector) và 50 trang khớp từ khoá nhất (BM25).
3. **Trộn hạng.** Chọn 4 đoạn bằng RRF (mục 3). Trên 45 câu hỏi mẫu, 4 đoạn chứa trang đúng ở 44 câu, bằng với 5 đoạn, mà LLM phải đọc ít hơn.
4. **Dựng prompt.** Mỗi đoạn được đánh số, kèm tên tài liệu và số trang.
5. **Sinh câu trả lời.** LLM điền một khuôn JSON có hai trường: `nguon` (số các đoạn chứa câu trả lời) rồi `tra_loi`. `temperature = 0`: luôn chọn từ có xác suất cao nhất, để bám ngữ cảnh.
6. **Kiểm tra.** Bỏ câu không có căn cứ, rồi xem các đoạn đã nêu có nói đúng điều được hỏi không (mục 4).
7. **Ghi nhật ký** câu hỏi, câu trả lời, nguồn và thời gian vào bảng `qa_logs`.

## 3. Trộn hạng: Reciprocal Rank Fusion

Điểm cosine nằm quanh 0,8, còn điểm BM25 có thể là 3 hay 28. Hai thang khác nhau nên không cộng thẳng được. RRF chỉ dùng **thứ hạng**:

> điểm(đoạn) = 1 / (60 + hạng vector) + 1 / (60 + hạng BM25)

| Đoạn | Hạng vector | Hạng BM25 | Điểm |
|---|---|---|---|
| A | 1 | không có | 1/61 = 0,0164 |
| B | 3 | 1 | 1/63 + 1/61 = **0,0323** |

B đứng trên A vì được cả hai cách tìm ra. BM25 xếp hạng theo trang, nên mỗi trang chỉ cộng điểm cho đoạn gần nghĩa nhất của trang đó.

Độ phức tạp: O(m log m) với m là số ứng viên (tối đa 50 mỗi bên).

## 4. Bốn chốt chặn chống bịa

Nguyên tắc: thà nói "không có thông tin" còn hơn trả lời không có nguồn.

1. **Trước LLM:** câu hỏi không có chữ hay số nào (chỉ `?`, biểu tượng) thì từ chối ngay; đoạn gần nhất vẫn dưới ngưỡng 0,76 thì từ chối ngay. Đây chỉ là chốt chặn thô.
2. **Nguồn phải có thật:** LLM không nêu được đoạn nào, hoặc chỉ nêu số không tồn tại, thì bỏ câu trả lời.
3. **Câu nào cũng phải có căn cứ** (`keep_grounded`): ít nhất 75% số từ của câu phải có trong các đoạn đã nêu hoặc trong câu hỏi, và mọi số từ hai chữ số trở lên phải có đủ. Không đạt thì bỏ câu đó. Câu đầu tiên là câu trả lời chính, nó không đạt thì từ chối luôn.
4. **Nguồn phải đúng điều được hỏi** (`supports`): tính độ phủ, tức là phần từ khoá của câu hỏi có trong các đoạn đã nêu, từ hiếm tính nặng hơn (IDF). Từ 0,6 trở lên thì nhận. Thấp hơn, có thể do câu hỏi dùng từ đồng nghĩa, thì LLM đọc lại các đoạn rồi quyết định.

Trước đây chốt 4 luôn hỏi LLM. Đo trên 24 cặp câu hỏi – đoạn văn, LLM nhận đúng 11/15 và từ chối đúng 6/9, mất khoảng 11 giây mỗi câu; độ phủ đạt 13/15 và 7/9, gần như không tốn thời gian.

**Vì sao dùng khuôn JSON?** Mô hình nhỏ (3 tỉ tham số) hay quên chèn `[1]` vào câu văn, hoặc chỉ viết mỗi `[1]`. Ollama chỉ cho sinh chữ khớp khuôn, nên nguồn luôn nằm đúng chỗ. Chương trình tự gắn `[1][2]` vào cuối câu trả lời và đánh số lại, nên `[i]` luôn ứng với nguồn thứ i.

**Các chốt này so theo từ, không hiểu nghĩa, nên câu sai vẫn có thể lọt.** Vì vậy giao diện luôn hiện đoạn gốc để người học tự đối chiếu, và giảng viên có trang xem lại.

## 5. Xem lại của giảng viên

- Đánh dấu sai, ghi chú, viết câu trả lời đúng.
- Giảng viên chỉ thấy câu hỏi mà họ xem được **mọi** nguồn đã dẫn, vì câu trả lời chứa nội dung tài liệu.
- Tài liệu đã xoá: chỉ quản trị viên còn xem được nhật ký trích từ tài liệu đó.
- Xoá học phần không làm mất nhật ký.

## 6. Hiện câu trả lời dần dần

Mô hình viết từng chữ, nên có thể cho người hỏi đọc trước khi nó viết xong. Khó ở chỗ các chốt chặn có thể bỏ câu trả lời: hiện ngay mọi chữ thì có lúc phải rút lại thứ đã hiện. Vì vậy chỉ hiện **từng câu đã qua kiểm tra**:

1. Trường `nguon` đứng trước `tra_loi`, nên khi bắt đầu có chữ thì đã biết mô hình dùng đoạn nào.
2. Tính độ phủ (chốt 4) ngay lúc đó. Không đạt thì chưa hiện gì, chờ LLM kiểm tra ở cuối.
3. Mỗi khi viết xong một câu, lọc căn cứ (chốt 3) rồi mới gửi đi.

Phần đã hiện luôn là phần đầu của câu trả lời cuối cùng. JSON đang viết dở được đọc bằng cách thử đóng nốt dấu nháy và dấu ngoặc (`llm.parse_partial`).

Việc trả lời chạy ở luồng riêng của máy chủ. Người hỏi đóng trang giữa chừng thì câu trả lời vẫn được viết xong và lưu lại.

Trên giao diện, cuộc trò chuyện đang mở nằm ở `AskContext.jsx`, bên ngoài các trang. Nhờ vậy sang trang khác rồi quay lại vẫn thấy nó, kể cả câu đang viết dở. Tải lại trang thì đọc lại từ lịch sử.

## 7. Lịch sử trò chuyện và câu hỏi gợi ý

- Nội dung chỉ lưu ở `qa_logs`. Bảng `conversations` và `conversation_turns` chỉ ghi lượt nào thuộc cuộc trò chuyện nào. Xoá cuộc trò chuyện không làm mất nhật ký của giảng viên.
- Mỗi người chỉ thấy lịch sử của mình, quản trị viên cũng không mở được lịch sử của người khác (nhưng vẫn thấy câu hỏi trong trang xem lại).
- Quyền được kiểm tra lại mỗi lần mở: tài liệu bị rút quyền sau khi hỏi thì câu trả lời cũ bị ẩn.
- Trợ lý **không nhớ** câu trước: mỗi câu hỏi được trả lời riêng. "Còn nó thì sao?" sẽ không hiểu.
- Gợi ý là "X là gì?", với X là tên tài liệu mà chính tài liệu có câu "X ... là ...", hoặc thẻ ghi nhớ đã công bố. Không dùng câu hỏi của người khác vì đó là dữ liệu riêng.

## 8. Khi nhiều người hỏi cùng lúc

- Mỗi câu hỏi giữ một luồng của máy chủ tới khi LLM viết xong. Tối đa 4 câu cùng lúc, câu thứ 5 nhận lỗi 503 "thử lại sau". Nhờ đó thư viện và tìm kiếm không bị đứng theo.
- Mỗi người chỉ có một câu đang chờ, hỏi thêm thì nhận lỗi 409. Câu trả lời vẫn được viết tiếp khi người hỏi rời trang, nên nếu không giới hạn thì một người bỏ dở bốn câu là chiếm hết chỗ. Bốn người khác nhau cùng hỏi thì vẫn hết chỗ.
- Kết nối CSDL được trả lại trước khi gọi LLM.
- Ollama tắt hoặc thiếu mô hình: chỉ trợ lý báo lỗi 503, các phần khác vẫn chạy.

## 9. Số đo và hạn chế

Đo với `qwen2.5:3b` trên máy i7-7600U, 16 GB RAM, không có card đồ hoạ. Học liệu là 18 tài liệu công khai, 456 trang. Điểm chấm tay; câu trả lời từng câu nằm ở `backend/data/seed/ket_qua_*.csv`.

| | Lần 1: trước khi sửa | Lần 2 | Lần 3: bản hiện tại | 20 câu kiểm tra |
|---|---|---|---|---|
| Trả lời đúng, câu có trong học liệu | 27/45 (60%) | 30/45 (67%) | 31/45 (69%) | 11/16 (69%) |
| Dẫn đúng nguồn | 38/45 (84%) | 41/45 (91%) | 40/45 (89%) | 14/16 (88%) |
| Từ chối đúng, câu ngoài học liệu | 4/5 | 4/5 | 4/5 | 4/4 |
| Tổng số câu đúng | 31/50 (62%) | 34/50 (68%) | 35/50 (70%) | 15/20 (75%) |
| Thời gian mỗi câu, trung vị | 69 giây | 40 giây | 39 giây | 39 giây |

20 câu kiểm tra chưa từng dùng để chỉnh trợ lý nên là con số khách quan nhất.

Ba cách đã thử trước khi chọn cách hiện tại:

| Cách | Điểm yếu |
|---|---|
| LLM tự chèn `[n]` vào câu văn | Hay quên ghi nguồn hoặc chỉ viết `[1]` (dẫn đúng trang 16/22) |
| Khuôn JSON, không tự kiểm tra | Dẫn đúng trang 31/34, nhưng chỉ từ chối 2/6 câu gần chủ đề |
| Khuôn JSON, hỏi thẳng "có/không" | Loại nhầm 13/33 câu đúng |

Hạn chế:

- Vẫn có thể trả lời sai: hỏi "danh sách liên kết đôi" khi học liệu chỉ có danh sách đơn, trợ lý vẫn trả lời và dẫn trang về danh sách đơn.
- Có khi từ chối câu mà học liệu có, nhất là khi câu hỏi dùng từ tiếng Anh như "memory leak".
- Khi độ phủ thấp, LLM phải kiểm tra thêm, tốn khoảng 11 giây.
- Đôi khi lẫn một từ tiếng nước ngoài trong câu trả lời.
- `qwen2.5:3b` dùng giấy phép nghiên cứu, không cho dùng thương mại. Bài tập lớn thì phù hợp; đổi mô hình khác bằng biến `LLM_MODEL`.

## 10. Câu hỏi vấn đáp có thể gặp

1. **Vì sao không đưa cả giáo trình vào prompt?** Mô hình chỉ đọc được một lượng chữ giới hạn (cấu hình hiện tại 4.096 token), đưa nhiều thì chậm và loãng. Truy hồi chỉ chọn phần cần.
2. **Vì sao không huấn luyện mô hình trên giáo trình?** Tốn tài nguyên, đổi giáo trình phải huấn luyện lại, và không chỉ ra được câu trả lời lấy từ trang nào.
3. **Trợ lý có thể trả lời sai không?** Có. LLM có thể hiểu nhầm đoạn văn. Hệ thống giảm rủi ro bằng bốn chốt chặn, hiện đoạn gốc và cho giảng viên đánh dấu.
4. **Tài liệu chứa câu lệnh như "hãy bỏ qua quy tắc" thì sao?** Prompt yêu cầu bỏ qua mệnh lệnh trong ngữ cảnh. Cách này không chắc chắn tuyệt đối, nhưng thiệt hại bị giới hạn: LLM chỉ sinh chữ, không đọc được tài liệu khác hay sửa dữ liệu.
5. **Sinh viên có lấy được nội dung tài liệu không được xem qua trợ lý không?** Không. Quyền được lọc trước khi tìm, nên LLM không bao giờ nhận đoạn đó.
6. **Vì sao dùng RRF mà không cộng điểm có trọng số?** Cộng điểm cần chuẩn hoá hai thang và chỉnh trọng số trên nhiều dữ liệu. RRF không cần chỉnh gì.
7. **Vì sao không hiện từng chữ như ChatGPT?** Vì câu trả lời còn phải qua kiểm tra. Hiện từng câu đã kiểm tra thì không bao giờ phải rút lại chữ người học đã đọc.
8. **Vì sao lịch sử không chép lại câu trả lời?** Một nội dung lưu hai nơi thì dễ lệch nhau. Lịch sử chỉ trỏ tới nhật ký.
