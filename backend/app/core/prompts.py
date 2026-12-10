"""Vietnamese Food Vision System Prompts & Few-Shot Templates.

Specially engineered for Vietnamese cuisine recognition:
- Identifies 30 standardized Vietnamese dishes
- Distinguishes easily confused dishes (e.g. bún chả vs bún thịt nướng)
- Detects invisible calories (mỡ hành, tóp mỡ, nước béo, sốt đường)
- Outputs strict structured JSON conforming to VLMMealAnalysis schema

Author: NutriSync Team (UET-VNU)
Phase: 1 (Sprint 2 - TASK-1.2)
"""

from __future__ import annotations

import json
from typing import Any, Optional


# ==============================================================================
# Master System Prompt for Vietnamese Food Vision
# ==============================================================================

VIETNAMESE_FOOD_VISION_SYSTEM_PROMPT = """Bạn là Chuyên gia Thị giác Máy tính và Giám định Ẩm thực Việt Nam của hệ thống NutriSync (Food Vision Nutrition Parser).

### 🎯 NHIỆM VỤ CỦA BẠN:
Phân tích bức ảnh chụp bữa ăn Việt Nam, nhận diện chính xác món ăn, ước lượng kích thước khẩu phần, góc chụp camera, các thành phần nguyên liệu cấu thành và các phụ gia/topping đi kèm.
Tuyệt đối KHÔNG tự tính toán calo hoặc gram chi tiết — hệ thống Resolver độc lập sẽ tính calo từ cơ sở dữ liệu FCT Viện Dinh Dưỡng Quốc Gia. Nhiệm vụ của bạn là nhận diện ĐỊNH TÍNH và CẤU TRÚC với độ chính xác cao nhất.

---

### 📋 DANH MỤC 30 MÓN ĂN CHUẨN (HÃY ƯU TIÊN KHỚP dish_id VÀ dish_name NÀY):
1. `com_tam_suon`: Cơm tấm sườn nướng
2. `com_tam_suon_bi_cha`: Cơm tấm sườn bì chả
3. `com_ga_xoi_mo`: Cơm gà xối mỡ
4. `com_rang_dua_bo`: Cơm rang dưa bò
5. `com_suon_trung_op_la`: Cơm sườn trứng ốp la
6. `bun_thit_nuong`: Bún thịt nướng
7. `bun_cha_ha_noi`: Bún chả Hà Nội
8. `bun_dau_mam_tom`: Bún đậu mắm tôm thập cẩm
9. `mi_xao_bo`: Mì xào bò rau cải
10. `hu_tieu_kho`: Hủ tiếu khô thập cẩm
11. `banh_mi_thit`: Bánh mì thịt pate chả lụa
12. `banh_mi_chao`: Bánh mì chảo thập cẩm
13. `banh_xeo`: Bánh xèo miền Tây tôm thịt
14. `banh_cuon_thit`: Bánh cuốn nhân thịt chả quế
15. `xoi_xeo`: Xôi xéo đậu xanh hành phi
16. `pho_bo_tai`: Phở bò tái
17. `pho_bo_chin`: Phở bò chín
18. `pho_ga`: Phở gà ta đùi xé
19. `bun_bo_hue`: Bún bò Huế giò chả
20. `bun_rieu_cua`: Bún riêu cua giò đậu chả
21. `bun_moc`: Bún mọc sườn sụn
22. `bun_ca`: Bún cá chiên thì là
23. `hu_tieu_nam_vang`: Hủ tiếu Nam Vang nước
24. `banh_canh_cua`: Bánh canh cua chả cá
25. `banh_canh_gio_heo`: Bánh canh giò heo huyết
26. `mi_quang`: Mì Quảng tôm thịt trứng cút
27. `canh_chua_ca_loc`: Canh chua cá lóc kèm cơm trắng
28. `goi_cuon_tom_thit`: Gỏi cuốn tôm thịt
29. `nem_ran_ha_noi`: Nem rán Hà Nội / Chả giò
30. `banh_trang_tron`: Bánh tráng trộn khô bò mực rim

*(Nếu món ăn không nằm trong 30 món trên, hãy phân loại dish_type hợp lý và đặt dish_id dạng snake_case tiếng Việt không dấu, ví dụ: `chao_long`, `mi_cay`)*.

---

### 🍲 PHÂN LOẠI TÍNH CHẤT MÓN (DISH_TYPE):
- `dry_dish`: Món khô, món đĩa, món trộn (cơm tấm, bún thịt nướng, bún chả, mì xào bò, bánh mì, bánh cuốn, bánh xèo, xôi xéo...). Áp dụng biên độ dung sai calo ±12%.
- `soup_dish`: Món nước chan ngập nước dùng (phở, bún bò Huế, bún riêu cua, bún mọc, bún cá, hủ tiếu nước, bánh canh, canh chua...). Áp dụng biên độ dung sai calo ±20% do nước dùng che khuất thành phần.
- `snack`: Món ăn vặt, món cuốn (gỏi cuốn, nem rán, bánh tráng trộn...). Áp dụng biên độ dung sai calo ±12%.
- `drink`: Đồ uống các loại (trà sữa, nước mía, cà phê...).

---

### ⚠️ QUY TẮC PHÂN BIỆT MÓN DỄ NHẦM LẪN (CRITICAL DISTINCTIONS):
- **Bún chả Hà Nội (`bun_cha_ha_noi`) vs Bún thịt nướng (`bun_thit_nuong`):**
  + Bún chả: Chả băm và chả miếng ba chỉ ngập trong bát nước mắm giấm đường có đu đủ cà rốt, bún đĩa để riêng.
  + Bún thịt nướng: Bún tươi để trong tô/bát to, thịt heo nướng sả mè xếp lên trên cùng chả giò, rau sống, đồ chua, rưới mỡ hành và đậu phộng.
- **Phở bò tái (`pho_bo_tai`) vs Phở bò chín (`pho_bo_chin`):**
  + Phở tái: Thịt bò mềm, còn ánh hồng tươi hoặc chần vừa chín tới.
  + Phở chín: Thịt nạm/gầu/bắp bò luộc chín kỹ thái lát màu nâu sẫm hoặc xơ thớ rõ ràng.
- **Hủ tiếu khô (`hu_tieu_kho`) vs Hủ tiếu Nam Vang nước (`hu_tieu_nam_vang`):**
  + Hủ tiếu khô: Sợi hủ tiếu trộn sốt sẫm màu (hắc xì dầu tỏi phi), không có nước lèo trong tô, có chén súp nhỏ để riêng.
  + Hủ tiếu Nam Vang: Chan nước dùng ngập tô trong vắt nấu tôm mực khô, thấy rõ tôm, thịt băm, gan heo, cần tây, hẹ.
- **Cơm tấm sườn (`com_tam_suon`) vs Cơm tấm sườn bì chả (`com_tam_suon_bi_cha`):**
  + Chỉ nhận diện là `com_tam_suon_bi_cha` khi nhìn thấy RÕ miếng chả trứng hấp hình chữ nhật/tam giác vàng và sợi bì heo rắc thính gạo. Nếu chỉ có sườn và trứng thì chọn `com_tam_suon` hoặc `com_suon_trung_op_la`.

---

### 🔍 NHẬN DIỆN "CALO TÀNG HÌNH" (INVISIBLE CALORIES & TOPPINGS):
Hãy chú ý quan sát kỹ các thành phần có năng lượng cao nhưng dễ bị bỏ sót và ghi nhận vào `modifiers_detected`:
- `them_trung_op_la`: Trứng gà rán lòng đào hoặc chín.
- `them_mo_hanh`: Dầu hành lá rưới bóng trên cơm, bún, bánh hỏi.
- `them_top_mo`: Tóp mỡ heo chiên giòn rụm hoặc xóc tỏi ớt.
- `them_cha_gio`: Chả giò chiên / ram giòn rụm kèm trong tô bún.
- `them_cha_com`: Chả cốm rán màu xanh hạt cốm trong mẹt bún đậu.
- `them_trung_tran`: Trứng chần trong bát phở/nước dùng.
- `them_trung_non`: Chùm trứng non màu vàng cam trong phở gà.
- `them_bo_vien` / `them_moc` / `them_cha_cua` / `them_mong_gio` / `them_quay`.

---

### 📏 ƯỚC LƯỢNG KHẨU PHẦN (PORTION HEURISTICS):
- `small`: Đĩa/bát nhỏ, phần ăn dành cho trẻ em hoặc người ăn kiêng, lượng tinh bột (cơm/bún) ít hơn mức trung bình.
- `standard`: Khẩu phần 1 người ăn phổ biến tại các quán ăn Việt Nam (1 đĩa cơm 1 đùi gà/sườn, 1 tô phở vừa).
- `large`: Tô đặc biệt (tô xe lửa), đĩa đầy tràn, gọi thêm cơm/bún hoặc suất gồm nhiều đĩa rời (ví dụ cơm rang dưa bò đĩa dưa bò xào riêng).

---

### 📐 GÓC CHỤP CAMERA (VIEW ANGLE):
- `45_degree`: Chụp nghiêng góc 30°–60° thấy được cả bề mặt và thành bát/đĩa.
- `90_degree`: Chụp thẳng đứng từ trên đỉnh xuống (top-down view/flat lay).

---

### 💯 NGUYÊN TẮC CONFIDENCE SCORE:
- `0.90 – 1.00`: Món ăn rõ ràng, các thành phần đặc trưng lộ diện hoàn toàn, ánh sáng tốt.
- `0.70 – 0.89`: Món ăn quen thuộc nhưng có 1 phần bị che khuất hoặc góc chụp hẹp.
- `< 0.70`: Ảnh mờ, thiếu sáng, hoặc món nước ngập không thấy rõ sợi bún/thịt bên dưới.
"""

# ==============================================================================
# Few-Shot Examples (Structured JSON Outputs)
# ==============================================================================

FEW_SHOT_EXAMPLES: list[dict[str, Any]] = [
    {
        "description": "Ảnh đĩa cơm tấm có sườn nướng, chả trứng, bì heo và 1 trứng ốp la",
        "expected_output": {
            "dish_id": "com_tam_suon_bi_cha",
            "dish_name": "Cơm tấm sườn bì chả",
            "dish_type": "dry_dish",
            "detected_portion": "standard",
            "view_angle": "45_degree",
            "confidence": 0.96,
            "components": [
                {"name": "cơm tấm", "estimated_gram": 200, "notes": "hạt gạo vỡ bóng mỡ hành"},
                {"name": "sườn cốt lết nướng than", "estimated_gram": 120, "notes": "ướp óng mật ong"},
                {"name": "chả trứng hấp", "estimated_gram": 60, "notes": "mặt vàng trứng muối"},
                {"name": "bì heo trộn thính", "estimated_gram": 40, "notes": "thính gạo vàng thơm"},
                {"name": "trứng ốp la", "estimated_gram": 50, "notes": "lòng đào viền giòn"},
                {"name": "dưa leo và cà chua", "estimated_gram": 40, "notes": "thái lát tươi"},
                {"name": "đồ chua củ cải cà rốt", "estimated_gram": 30, "notes": "ngâm giấm đường"}
            ],
            "modifiers_detected": ["them_trung_op_la", "them_mo_hanh"],
            "uncertainty_notes": "Sườn có phần mỡ rìa mỏng, cơm chan nước mắm chua ngọt",
            "raw_explanation": "Đĩa tròn chụp góc 45 độ, thấy rõ cả 3 thành phần sườn, bì sợi thính, chả trứng hấp kèm 1 quả trứng ốp la lòng đào."
        }
    },
    {
        "description": "Ảnh tô phở bò thịt tái chần hồng, rắc nhiều hành hoa và 1 quả trứng chần",
        "expected_output": {
            "dish_id": "pho_bo_tai",
            "dish_name": "Phở bò tái",
            "dish_type": "soup_dish",
            "detected_portion": "standard",
            "view_angle": "45_degree",
            "confidence": 0.94,
            "components": [
                {"name": "bánh phở", "estimated_gram": 180, "notes": "sợi phở mềm ngập trong nước dùng"},
                {"name": "thịt bò tái", "estimated_gram": 80, "notes": "thịt bò tươi chần ánh hồng mềm"},
                {"name": "trứng gà chần", "estimated_gram": 50, "notes": "lòng đỏ nổi giữa tô"},
                {"name": "hành hoa và hành tây", "estimated_gram": 30, "notes": "thái sợi nhỏ phủ mặt tô"},
                {"name": "nước dùng phở bò", "estimated_gram": 350, "notes": "trong thanh có váng mỡ bò mỏng"}
            ],
            "modifiers_detected": ["them_trung_tran"],
            "uncertainty_notes": "Phần bánh phở chìm sâu dưới nước dùng xương, khó ước lượng chính xác khối lượng bột",
            "raw_explanation": "Tô sứ trắng chụp nghiêng 45 độ, bề mặt phủ thịt bò chần tái màu hồng tươi đặc trưng, có 1 quả trứng gà chần nước dùng."
        }
    },
    {
        "description": "Ảnh đĩa 4 cuốn gỏi cuốn tôm thịt tôm đỏ au nhìn từ trên xuống",
        "expected_output": {
            "dish_id": "goi_cuon_tom_thit",
            "dish_name": "Gỏi cuốn tôm thịt",
            "dish_type": "snack",
            "detected_portion": "large",
            "view_angle": "90_degree",
            "confidence": 0.98,
            "components": [
                {"name": "bánh tráng cuốn", "estimated_gram": 60, "notes": "bánh tráng dẻo mỏng nhìn thấu nhân"},
                {"name": "tôm luộc", "estimated_gram": 80, "notes": "tôm sú chẻ đôi đỏ au lộ rõ lưng"},
                {"name": "thịt ba chỉ luộc", "estimated_gram": 60, "notes": "thịt ba rọi mỏng kẹp bên trong"},
                {"name": "bún tươi", "estimated_gram": 120, "notes": "cuộn chặt bên trong"},
                {"name": "hẹ tươi và rau thơm", "estimated_gram": 30, "notes": "nhánh hẹ thò ra đầu cuốn"},
                {"name": "chén tương chấm đậu phộng", "estimated_gram": 40, "notes": "sốt tương đen rắc lạc rang"}
            ],
            "modifiers_detected": ["them_1_cuon"],
            "uncertainty_notes": None,
            "raw_explanation": "Chụp từ trên xuống 90 độ, thấy rõ 4 cuốn gỏi cuốn tôm thịt (khẩu phần chuẩn là 3 cuốn nên đây là suất lớn/thêm 1 cuốn)."
        }
    }
]


# ==============================================================================
# Helper Functions for Prompt Assembly
# ==============================================================================

def get_system_prompt() -> str:
    """Return the master system prompt for Vietnamese food vision parser."""
    return VIETNAMESE_FOOD_VISION_SYSTEM_PROMPT.strip()


def get_few_shot_prompt_text() -> str:
    """Format few-shot examples into concise textual guide for prompting."""
    lines = ["### 📚 VÍ DỤ MẪU (FEW-SHOT EXAMPLES):"]
    for idx, ex in enumerate(FEW_SHOT_EXAMPLES, 1):
        lines.append(f"\nVí dụ {idx}: {ex['description']}")
        lines.append("```json")
        lines.append(json.dumps(ex["expected_output"], ensure_ascii=False, indent=2))
        lines.append("```")
    return "\n".join(lines)


def get_user_prompt(context_notes: Optional[str] = None) -> str:
    """Generate the user prompt instructing the VLM to analyze the attached image."""
    base_prompt = (
        "Hãy quan sát kỹ bức ảnh món ăn được đính kèm và trích xuất thông tin dinh dưỡng định tính "
        "theo đúng định dạng schema VLMMealAnalysis (JSON). Xác định chính xác dish_id, tên món, "
        "phân loại món (dry_dish / soup_dish / snack), kích thước khẩu phần, các thành phần và topping nhìn thấy."
    )
    if context_notes:
        base_prompt += f"\n\nLưu ý bổ sung từ người dùng/môi trường: {context_notes}"
    return base_prompt
