# Trợ lý trả lời câu hỏi có dẫn nguồn

Người trình bày: Nguyễn Đức Anh. Mã: `backend/app/modules/rag/` (`pipeline.py`, `llm.py`, `service.py`, `router.py`). Đọc [rag_truy_hoi.md](rag_truy_hoi.md) trước.

## 1. Ý tưởng

Mô hình ngôn ngữ (LLM) viết trôi chảy nhưng có thể bịa. RAG (sinh câu trả lời có truy hồi) không hỏi thẳng LLM, mà tìm các đoạn học liệu liên quan trước, rồi yêu cầu LLM chỉ trả lời từ các đoạn đó và nêu số của đoạn đã dùng.

```
câu hỏi ──► vector ──┐
        └─► BM25 ────┴─► trộn hạng (RRF) ─► 5 đoạn ─► LLM trả lời ─► LLM tự kiểm tra ─► câu trả lời + nguồn
```

LLM chạy trên chính máy chủ qua Ollama, nên câu hỏi và học liệu không gửi ra ngoài.

## 2. Các bước

1. **Lọc quyền.** Tính tập phiên bản người hỏi được xem. Mọi bước sau chỉ tìm trong tập này.
2. **Truy hồi.** Lấy 50 đoạn gần nghĩa nhất (vector) và 50 trang khớp từ khoá nhất (BM25).
3. **Trộn hạng.** Chọn 5 đoạn bằng RRF (mục 3).
4. **Dựng prompt.** Mỗi đoạn được đánh số, kèm tên tài liệu và số trang.
5. **Sinh câu trả lời.** LLM điền một khuôn JSON có hai trường: `nguon` (số các đoạn chứa câu trả lời) rồi `tra_loi`. `temperature = 0`: luôn chọn từ có xác suất cao nhất, để bám ngữ cảnh.
6. **Tự kiểm tra.** Gọi LLM lần hai, chỉ đưa câu hỏi và các đoạn đã nêu, hỏi xem đoạn có trả lời đúng câu hỏi không (mục 4).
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

## 4. Ba chốt chặn chống bịa

Nguyên tắc: thà nói "không có thông tin" còn hơn trả lời không có nguồn.

1. **Trước LLM:** đoạn gần nhất vẫn dưới ngưỡng 0,76 thì từ chối ngay. Đây chỉ là chốt chặn thô.
2. **Nguồn phải có thật:** LLM không nêu được đoạn nào, hoặc chỉ nêu số không tồn tại, thì bỏ câu trả lời.
3. **Nguồn phải đúng điều được hỏi:** LLM đọc lại riêng các đoạn đã nêu, viết ra "câu hỏi về gì" và "đoạn nói về gì", rồi mới kết luận có hay không. Chốt này chặn các câu gần chủ đề, ví dụ hỏi "cây đỏ đen" mà học liệu chỉ có cây AVL.

**Vì sao dùng khuôn JSON?** Mô hình nhỏ (3 tỉ tham số) hay quên chèn `[1]` vào câu văn, hoặc chỉ viết mỗi `[1]`. Ollama chỉ cho sinh chữ khớp khuôn, nên nguồn luôn nằm đúng chỗ. Chương trình tự gắn `[1][2]` vào cuối câu trả lời và đánh số lại, nên `[i]` luôn ứng với nguồn thứ i.

**Chốt 3 vẫn do LLM phán đoán nên có thể sai.** Vì vậy giao diện luôn hiện đoạn gốc để người học tự đối chiếu, và giảng viên có trang xem lại.

## 5. Xem lại của giảng viên

- Đánh dấu sai, ghi chú, viết câu trả lời đúng.
- Giảng viên chỉ thấy câu hỏi mà họ xem được **mọi** nguồn đã dẫn, vì câu trả lời chứa nội dung tài liệu.
- Tài liệu đã xoá: chỉ quản trị viên còn xem được nhật ký trích từ tài liệu đó.
- Xoá học phần không làm mất nhật ký.

## 6. Khi nhiều người hỏi cùng lúc

- Mỗi câu hỏi giữ một luồng của máy chủ tới khi LLM viết xong. Tối đa 4 câu cùng lúc, câu thứ 5 nhận lỗi 503 "thử lại sau". Nhờ đó thư viện và tìm kiếm không bị đứng theo.
- Kết nối CSDL được trả lại trước khi gọi LLM.
- Ollama tắt hoặc thiếu mô hình: chỉ trợ lý báo lỗi 503, các phần khác vẫn chạy.

## 7. Số đo và hạn chế

Đo với `qwen2.5:3b` trên máy i7-7600U, 16 GB RAM, không có card đồ hoạ. Học liệu là 20 đoạn ngắn tự viết, 22 câu hỏi mới chưa từng dùng để chỉnh prompt.

| Phép đo | Kết quả |
|---|---|
| Câu có trong học liệu: dẫn đúng trang | 10/12 (2 câu còn lại bị từ chối, không câu nào dẫn sai trang) |
| Câu không có trong học liệu: từ chối đúng | 9/10 |
| Thời gian mỗi câu | trung vị 22 giây, lâu nhất 36 giây |

Số câu còn ít và học liệu do nhóm tự soạn, nên đây là kiểm tra ban đầu, **chưa phải kết quả đánh giá để đưa vào báo cáo**. Cần đo lại trên giáo trình thật.

Ba cách đã thử trước khi chọn cách hiện tại:

| Cách | Điểm yếu |
|---|---|
| LLM tự chèn `[n]` vào câu văn | Hay quên ghi nguồn hoặc chỉ viết `[1]` (dẫn đúng trang 16/22) |
| Khuôn JSON, không tự kiểm tra | Dẫn đúng trang 31/34, nhưng chỉ từ chối 2/6 câu gần chủ đề |
| Khuôn JSON, hỏi thẳng "có/không" | Loại nhầm 13/33 câu đúng |

Hạn chế:

- Vẫn có thể trả lời sai: hỏi "danh sách liên kết đôi" khi học liệu chỉ có danh sách đơn, trợ lý vẫn trả lời và dẫn trang về danh sách đơn.
- Có khi từ chối câu mà học liệu có, nhất là khi câu hỏi dùng từ tiếng Anh như "memory leak".
- Bước tự kiểm tra tốn thêm khoảng 7–10 giây mỗi câu.
- `qwen2.5:3b` dùng giấy phép nghiên cứu, không cho dùng thương mại. Bài tập lớn thì phù hợp; đổi mô hình khác bằng biến `LLM_MODEL`.

## 8. Câu hỏi vấn đáp có thể gặp

1. **Vì sao không đưa cả giáo trình vào prompt?** Mô hình chỉ đọc được một lượng chữ giới hạn (cấu hình hiện tại 4.096 token), đưa nhiều thì chậm và loãng. Truy hồi chỉ chọn phần cần.
2. **Vì sao không huấn luyện mô hình trên giáo trình?** Tốn tài nguyên, đổi giáo trình phải huấn luyện lại, và không chỉ ra được câu trả lời lấy từ trang nào.
3. **Trợ lý có thể trả lời sai không?** Có. LLM có thể hiểu nhầm đoạn văn. Hệ thống giảm rủi ro bằng ba chốt chặn, hiện đoạn gốc và cho giảng viên đánh dấu.
4. **Tài liệu chứa câu lệnh như "hãy bỏ qua quy tắc" thì sao?** Prompt yêu cầu bỏ qua mệnh lệnh trong ngữ cảnh. Cách này không chắc chắn tuyệt đối, nhưng thiệt hại bị giới hạn: LLM chỉ sinh chữ, không đọc được tài liệu khác hay sửa dữ liệu.
5. **Sinh viên có lấy được nội dung tài liệu không được xem qua trợ lý không?** Không. Quyền được lọc trước khi tìm, nên LLM không bao giờ nhận đoạn đó.
6. **Vì sao dùng RRF mà không cộng điểm có trọng số?** Cộng điểm cần chuẩn hoá hai thang và chỉnh trọng số trên nhiều dữ liệu. RRF không cần chỉnh gì.
