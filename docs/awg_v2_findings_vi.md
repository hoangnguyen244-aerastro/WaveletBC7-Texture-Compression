# AWG v2: kết luận về bộ chọn và giới hạn khoa học

Dữ liệu đã kiểm toán: [936 quan sát và báo cáo](../evidence/awg_v2_train72/REPORT.md), [CSV](../evidence/awg_v2_train72/raw_72x13.csv), [kiểm toán](../evidence/awg_v2_train72/VALIDATION.json).

![Đường biên PSNR–CPU time trên 72 train](../evidence/awg_v2_train72/pareto_quality_time.png)

![Thay đổi PSNR theo ngân sách BC7-refinement](../evidence/awg_v2_train72/gain_vs_upgrade_budget.png)

## Kết luận

Qua 72 texture TRAIN 1024×1024, phương án error-only với ba ngân sách 10/25/50%, BC7 fast và BC7 full đều nằm trên đường biên Pareto theo mean PSNR và mean native encoding time.

Các phương án dựa trên Haar-wavelet hiện tại không nằm trên đường biên Pareto. Không thể dùng kết quả tăng tốc của **error-only** để nói Wavelet đã cải thiện BC7.

Các lựa chọn sử dụng theo nhu cầu:

- `upgrade_error_10`: thiên tốc độ; 44,351 dB, 90,75 ms, mất trung bình 0,813 dB so với full BC7.
- `upgrade_error_25`: cân bằng theo điều kiện mất không quá 0,5 dB PSNR trung bình trên TRAIN; 44,747 dB, 168,08 ms.
- `upgrade_error_50`: thiên chất lượng; 45,022 dB, 297,54 ms, chỉ thấp hơn baseline 0,142 dB.

Đây là số đo **CPU hosted runner**, các ngưỡng được chọn sau khi đã xem dữ liệu TRAIN. Chưa có benchmark độc lập mới hoặc phép so sánh với các encoder BC7 khác; không đạt giảm dung lượng BC7/VRAM vì 8 bpp cố định. Cần một dataset nguồn ngoài và đo trên PC cố định để đưa kết luận xác nhận.

[File cấu hình ba lựa chọn Pareto](../configs/awg_v2_pareto_profiles.json) · [Thí nghiệm Windows và crosscheck Microsoft BC7](https://github.com/hoangnguyen244-aerastro/WaveletBC7-Texture-Compression/actions/runs/47484784733)
