# Phần B – Học máy và Tích hợp phần mềm

Phần B của Bài tập 2 (A2B) yêu cầu bạn làm việc cùng nhóm để triển khai các thuật toán ML (Học máy) nhằm huấn luyện các mô hình ML để dự đoán giao thông và tích hợp bộ dự đoán giao thông với Phần A để phát triển một hệ thống TBRGS (Hệ thống hướng dẫn lộ trình dựa trên giao thông) hoạt động hoàn chỉnh.

Trong Phần B của Bài tập 2, nhóm có thể sử dụng bất kỳ kỹ thuật học máy nào hoặc kết hợp chúng. Bạn nên tận dụng các thư viện hiện có như PyTorch, tensorflow, Keras, v.v. Chúng tôi sẽ cung cấp cho bạn một bộ dữ liệu nhỏ từ VicRoads cho thành phố Boroondara, chỉ chứa dữ liệu lưu lượng giao thông (số lượng xe đi qua một giao lộ sau mỗi 15 phút). Bạn nên sử dụng bộ dữ liệu này cho các mục đích sau: huấn luyện các mô hình ML để dự đoán tình trạng giao thông và kiểm tra/đánh giá hiệu suất của các mô hình. Ít nhất, hệ thống TBRGS của bạn sẽ cần bao gồm hai kỹ thuật học sâu cơ bản là **LSTM** và **GRU**. Hệ thống TBRGS của bạn cũng sẽ cần triển khai ít nhất một kỹ thuật khác (do bạn xác định và được người hướng dẫn chấp thuận) để huấn luyện một mô hình học máy (ML) khác và đưa ra sự so sánh toàn diện giữa các mô hình khác nhau. Chương trình của bạn ít nhất sẽ cần triển khai các tính năng sau:

- Ở mức tối thiểu, TBRGS sẽ phải có khả năng huấn luyện các mô hình ML bằng bộ dữ liệu Boroondara và đưa ra các dự đoán có ý nghĩa dựa trên các mô hình này.
- Một giao diện người dùng (GUI) sẽ có sẵn để người dùng nhập dữ liệu, cài đặt tham số và trực quan hóa (và một tệp cấu hình cho các giá trị mặc định).

---

## Vấn đề Hướng dẫn Lộ trình dựa trên Giao thông

Trong vấn đề này, có bốn nhiệm vụ chính cho nhóm:

1. Triển khai chương trình xử lý dữ liệu để trích xuất dữ liệu từ bộ dữ liệu đã cho và lưu trữ trong các cấu trúc dữ liệu phù hợp để cho phép huấn luyện/kiểm tra các mô hình ML.
2. Triển khai các thuật toán ML để huấn luyện các mô hình ML cho việc dự đoán lưu lượng giao thông bằng cách sử dụng bộ dữ liệu được cung cấp.
3. Triển khai ước tính thời gian di chuyển cho mỗi cạnh trên bản đồ của khu vực Boroondara.
4. Tích hợp Phần A của Bài tập 2 với TBRGS để thay thế các nút bằng các giao lộ, chi phí của mỗi cạnh bằng thời gian di chuyển và thực hiện tính toán để tìm ra k tuyến đường hàng đầu để đi từ O đến D cho bất kỳ cặp (O,D) điểm đi và điểm đến nào được đưa ra.

---

## Yêu cầu Hệ thống

Đối với bài tập này, chúng tôi kỳ vọng nhóm sẽ triển khai các phương pháp xử lý dữ liệu và các thuật toán ML khác nhau (bao gồm LSTM và GRU) để huấn luyện các mô hình ML cho việc dự đoán giao thông. Nhóm sẽ cần sử dụng bộ dữ liệu đã cho để huấn luyện và cũng để kiểm tra các mô hình ML nhằm đánh giá hiệu suất của chúng.

Nhóm cũng sẽ cần chuyển đổi các chương trình bạn đã phát triển trước đó cho Bài tập 2A để cho phép nó tìm kiếm các lộ trình tối ưu trên bản đồ Boroondara. Chi phí cạnh sẽ cần được thay thế bằng thời gian di chuyển dự đoán và sau đó, các lộ trình tối ưu có thể được tính toán và trả về.

Phiên bản cơ bản của TBRGS sẽ dành cho khu vực Boroondara. Người dùng có thể chỉ định điểm đi và điểm đến cho chuyến đi của họ dưới dạng số hiệu vị trí SCATS (ví dụ: điểm đi O = 2000 [giao lộ WARRIGAL_RD/TOORAK_RD] và điểm đến D = 3002 [giao lộ DENMARK_ST/BARKERS_RD]). Hệ thống sau đó sẽ trả về tối đa năm (5) tuyến đường từ O đến D với thời gian di chuyển ước tính dọc theo mỗi tuyến đường. Để đơn giản hóa việc tính toán, bạn có thể đưa ra một số giả định:

- (i) Giới hạn tốc độ trên mọi liên kết sẽ giống nhau và được đặt ở mức 60 km/h.
- (ii) Thời gian di chuyển từ vị trí SCATS A đến vị trí SCATS B có thể được xấp xỉ bằng một biểu thức đơn giản dựa trên lưu lượng tích lũy mỗi giờ tại vị trí SCATS B và khoảng cách giữa A và B (Chúng tôi sẽ cung cấp một cách đơn giản hóa để chuyển đổi từ lưu lượng giao thông sang thời gian di chuyển; Xem tài liệu **Traffic Flow to Travel Time Conversion v1.0.PDF** trên Canvas).
- (iii) Có một khoảng thời gian trễ trung bình là 30 giây để đi qua mỗi giao lộ có kiểm soát.

Lưu ý rằng, mục tiêu không phải là để làm tốt hơn Google Maps mà là để sử dụng các kỹ thuật AI bạn đã học (ví dụ: học máy để dự báo lưu lượng giao thông, tìm kiếm dựa trên đồ thị cho các lộ trình tối ưu) để giải quyết một vấn đề thực tế.

---


## Thang điểm

| Yêu cầu | Điểm |
|---|---|
| Triển khai các chương trình xử lý dữ liệu phù hợp để trích xuất dữ liệu từ bộ dữ liệu được cung cấp và lưu trữ dữ liệu trong các cấu trúc dữ liệu phù hợp để cho phép các mô hình ML được huấn luyện và kiểm tra | 9 |
| Triển khai ít nhất 3 thuật toán ML (bao gồm LSTM, GRU và một thuật toán do bạn chọn) để dự đoán lưu lượng giao thông | 7 × 3 = 21 |
| Thực hiện đánh giá toàn diện để so sánh các mô hình ML khác nhau | 15 |
| Tích hợp Phần A (A2A) và Phần B để phát triển một phần mềm hoàn chỉnh (end-to-end) cho TBRGS | 15 |
| Kiểm thử: Ít nhất 15 trường hợp kiểm thử đã được tạo ra để bao quát các kịch bản vấn đề khác nhau. Kết quả kiểm thử đã được kiểm tra và ghi lại. | 10 |
| Báo cáo: Rõ ràng và cung cấp đầy đủ thông tin về vấn đề và thuật toán/giải pháp của bạn VÀ những hiểu biết bạn có được thông qua chương trình của mình. | 15 |
| Nghiên cứu: Nếu bạn thể hiện một số sáng kiến trong việc nghiên cứu về vấn đề và giải pháp, hoặc thực hiện các bài kiểm tra mở rộng để cung cấp dữ liệu thú vị về các thuật toán, hoặc có được một số tối ưu hóa thông minh, v.v. với một phần Nghiên cứu được viết tốt trong báo cáo để thảo luận và chứng minh những sáng kiến này | 15 |
| Thực hành lập trình tốt (mã được thiết kế tốt, cấu trúc tốt với các chú thích rõ ràng và hữu ích). Việc không tuân thủ sẽ dẫn đến các hình phạt. | — |
| **Tổng cộng** | **100** |

**Đối với mỗi sinh viên cá nhân** (điểm tối đa cho Bài tập 2B là 100, tối thiểu là 0):

| Hình phạt | Điểm |
|---|---|
| Không cung cấp các bản cập nhật tiến độ bài tập trong lớp cho người hướng dẫn | Lên đến -10 |
| Không đóng góp vào công việc do nhóm thực hiện hoặc không hợp tác với các thành viên khác trong nhóm để đạt được kết quả mong muốn cho dự án | Lên đến -60 |

**Ghi chú:**
1. Một nhóm có thể đạt được điểm rất cao cho A2B nhưng một thành viên trong nhóm vẫn có thể nhận điểm thấp vì sinh viên đó không đến lớp để cung cấp các bản cập nhật tiến độ bài tập cho người hướng dẫn hoặc sinh viên đó không đóng góp cho bài tập hoặc cả hai.
2. Vì A2B đóng góp 50% vào Bài tập 2, điểm tối đa bạn sẽ thấy trên Canvas cho Bài tập 2 Phần B là **50**, chứ không phải 100.

---

## Ý tưởng Sáng kiến Nghiên cứu

- Phiên bản tiêu chuẩn của hệ thống chỉ xử lý một khu vực nhỏ của Melbourne (thành phố Boroondara) và sử dụng một bộ dữ liệu rất nhỏ (dữ liệu lưu lượng giao thông cho tháng 10 năm 2006). Theo sáng kiến nghiên cứu này, bạn có thể xem xét các bộ dữ liệu toàn diện hơn từ VicRoads cho toàn bộ Victoria trong nhiều năm. Việc xử lý dữ liệu cho lượng lớn dữ liệu sẽ là một thách thức.
- Bộ dữ liệu được cung cấp có thể không cung cấp cho bạn tất cả các chi tiết bạn cần. Bạn có thể muốn xem xét các nguồn dữ liệu mở khác. Một bộ dữ liệu tốt có thể được tìm thấy tại đây: https://discover.data.vic.gov.au/dataset/traffic-signal-volume-data. Một số nguồn dữ liệu phổ biến khác là: https://github.com/mas-dse-c6sander/DSE_Cohort2_Traffic_Capstone/wiki/PeMS-Data-Information và https://www.data.gov.uk/dataset/9562c512-4a0b-45ee-b6ad-afc0f99b841f/highways-england-network-journey-time-and-traffic-flow-data.
- Trực quan hóa các dự đoán hệ thống và đề xuất lộ trình của bạn. Lấy cảm hứng từ Google Maps Traffic, bạn có thể xây dựng thứ gì đó tương tự bằng cách sử dụng các nguồn tài nguyên mã nguồn mở như OpenStreetMap? Lưu ý: Vì một số lý do, Vĩ độ và Kinh độ của các vị trí SCATS không khớp chính xác với các giao lộ thực tế trên Google Maps; bạn sẽ phải thực hiện các điều chỉnh để khắc phục vấn đề này.
- Đối với các ý tưởng khác, vui lòng tự nghiên cứu và thảo luận với những người hướng dẫn của bạn để nhận được sự chấp thuận của họ trước khi thực hiện thành phần nghiên cứu.
