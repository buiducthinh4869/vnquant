"""Bảng ánh xạ IO_MAP bản chốt (đóng băng 15/12/2026, trước khi nhìn kết quả tầng 1).

Nguồn sự thật cho docs/IO_MAP_v5.md mục "Bản chốt". Mọi thay đổi sau ngày chốt là một lần thử mới
(ghi results/experiments.jsonl).

Mỗi nhóm con: ngành (sector, khóa hiển thị), mã, trọng số w_{g,m} trên TOÀN BỘ nguyên vật liệu
(phần còn lại là "không có giá", Δln P = 0), giá đầu ra (Pink Sheet, nếu có), độ trễ (quý) của chỉ
số chi phí, dấu kỳ vọng của chi phí lên ΔGM (-1 hoặc 0), và có quy đổi sang VND không.
Tên hàng hóa = tên cột của Pink Sheet (data/raw/v5/worldbank/pink_monthly.csv).
"""
FROZEN = "2026-12-15"

BRENT, COAL, GAS = "Crude oil, Brent", "Coal, Australian", "Natural gas index"
ORE, ZINC, ALU = "Iron ore, cfr spot", "Zinc", "Aluminum"
PHOS, UREA, DAP = "Phosphate rock", "Urea", "DAP"
CORN, SOYM, PALM, SUGAR, BARLEY = "Maize", "Soybean meal", "Palm oil", "Sugar, world", "Barley"
COTTON, FISHM, SHRIMP = "Cotton, A Index", "Fish meal", "Shrimps, Mexican"

# Quy tắc cho ngành Thịnh không ghi số riêng: trọng số trong bản dự thảo (tổng 1 trong phần có giá)
# nhân 0,7, phần "không có giá" 0,3; nhựa và nhiên liệu nhà máy nhiệt điện nhân 0,9 (hạt nhựa,
# nhiên liệu chiếm gần hết nguyên vật liệu). Ghi trước khi nhìn kết quả.
GROUPS = {
    # Thép (bản chốt mục 3); độ trễ 1 quý (mục 7)
    "steel_int": dict(sector="steel", members=["HPG"], w={ORE: 0.6, COAL: 0.3}, out=None, lag=1, sign=-1),
    "steel_down": dict(sector="steel", members=["HSG", "NKG", "VGS"], w={ORE: 0.3, COAL: 0.15, ZINC: 0.1},
                       out=None, lag=1, sign=-1),
    # Phân bón (mục 4): DPM gắn giá dầu FO (Brent đại diện); DCM chưa xác minh: giữ chỉ số khí
    "fert_urea_fo": dict(sector="fert", members=["DPM"], w={BRENT: 0.7}, out=UREA, lag=1, sign=-1),
    "fert_urea_gas": dict(sector="fert", members=["DCM"], w={GAS: 0.7}, out=UREA, lag=1, sign=-1),
    "fert_dap": dict(sector="fert", members=["DDV"], w={PHOS: 0.7}, out=DAP, lag=1, sign=-1),
    # Hóa chất; độ trễ 1 quý
    "chem": dict(sector="chem", members=["DGC", "CSV", "PAT", "PLC", "HVT"],
                 w={PHOS: 0.28, BRENT: 0.21, COAL: 0.21}, out=DAP, lag=1, sign=-1),
    # Thực phẩm và đồ uống (mục 5)
    "food_sugar": dict(sector="food", members=["SBT", "QNS", "LSS", "SLS"], w={}, out=SUGAR, lag=0, sign=-1),
    "food_beer": dict(sector="food", members=["SAB", "SMB", "SBB", "WSB"], w={BARLEY: 0.3, ALU: 0.25},
                      out=None, lag=0, sign=-1),
    "food_feed": dict(sector="food", members=["DBC", "BAF"], w={CORN: 0.4, SOYM: 0.3}, out=None, lag=0, sign=-1),
    "food_cons": dict(sector="food", members=["KDC"], w={PALM: 0.3, SUGAR: 0.1}, out=None, lag=0, sign=-1),
    # Dệt may (mục 6): STK là sợi polyester, không kéo sợi bông
    "tex_yarn": dict(sector="tex", members=["STK"], w={BRENT: 0.5}, out=None, lag=0, sign=-1),
    "tex_garm": dict(sector="tex", members=["TNG", "MSH", "M10", "TCM", "VGG"], w={COTTON: 0.15, BRENT: 0.1},
                     out=None, lag=0, sign=-1),
    # Thủy sản
    "fish": dict(sector="fish", members=["VHC", "ANV", "IDI", "ACL"], w={FISHM: 0.35, SOYM: 0.35},
                 out=None, lag=0, sign=-1),
    "fish_shrimp": dict(sector="fish", members=["FMC", "MPC", "CMX"], w={FISHM: 0.35, SOYM: 0.35},
                        out=SHRIMP, lag=0, sign=-1),
    # Nhựa; độ trễ 1 quý
    "plastic": dict(sector="plastic", members=["BMP", "NTP", "AAA", "APH", "DAG", "RDP"], w={BRENT: 0.72, GAS: 0.18},
                    out=None, lag=1, sign=-1),
    # Xi măng và vật liệu
    "cement": dict(sector="cement", members=["HT1", "BCC", "BTS", "HOM", "VGC", "VCS", "PTB", "KSB"],
                   w={COAL: 0.49, BRENT: 0.21}, out=None, lag=0, sign=-1),
    # Điện (mục 8): dấu 0 cho nhiên liệu; không có REE; thủy điện không có lượng mưa
    "power_coal": dict(sector="power", members=["QTP", "HND", "PPC"], w={COAL: 0.9}, out=None, lag=0, sign=0),
    "power_gas": dict(sector="power", members=["NT2", "POW"], w={GAS: 0.9}, out=None, lag=0, sign=0),
    "power_hydro": dict(sector="power", members=["VSH", "SJD", "CHP", "GEG", "TTA", "NED", "VPD"], w={},
                        out=None, lag=0, sign=0),
}
SECTORS = {
    "steel": ("Steel", "Thép"), "fert": ("Fertiliser", "Phân bón"), "chem": ("Chemicals", "Hóa chất"),
    "food": ("Food and beverage", "Thực phẩm và đồ uống"), "tex": ("Textiles", "Dệt may"),
    "fish": ("Seafood", "Thủy sản"), "plastic": ("Plastics", "Nhựa"),
    "cement": ("Cement and materials", "Xi măng và vật liệu"), "power": ("Power", "Điện"),
}
SUBNAMES = {
    "steel_int": ("Integrated steel", "Thép liên hợp"), "steel_down": ("Coated sheet and pipe", "Tôn, ống thép"),
    "fert_urea_fo": ("Urea (oil-linked gas)", "Urê (khí theo giá dầu)"), "fert_urea_gas": ("Urea (gas)", "Urê (khí)"),
    "fert_dap": ("DAP", "DAP"), "chem": ("Chemicals", "Hóa chất"), "food_sugar": ("Sugar", "Mía đường"),
    "food_beer": ("Beer", "Bia"), "food_feed": ("Feed and livestock", "Thức ăn chăn nuôi"),
    "food_cons": ("Packaged food", "Thực phẩm tiêu dùng"), "tex_yarn": ("Yarn", "Sợi"),
    "tex_garm": ("Garments", "May mặc"), "fish": ("Pangasius", "Cá tra"), "fish_shrimp": ("Shrimp", "Tôm"),
    "plastic": ("Plastics", "Nhựa"), "cement": ("Cement and materials", "Xi măng và vật liệu"),
    "power_coal": ("Coal power", "Nhiệt điện than"), "power_gas": ("Gas power", "Nhiệt điện khí"),
    "power_hydro": ("Hydro and renewables", "Thủy điện, tái tạo"),
}
# Loại khỏi khối D (bản chốt): phân phối thép, sữa, tập đoàn đa ngành, REE, mã chưa xác minh
EXCLUDED = {
    "TLH": "steel distribution", "SMC": "steel distribution", "TVN": "steel distribution",
    "TIS": "blast furnace not verified in annual report", "POM": "bought-in billet not verified",
    "VNM": "dairy: no priced input", "MCM": "dairy: no priced input",
    "MSN": "conglomerate", "PAN": "conglomerate", "MCH": "Masan subsidiary", "MML": "Masan subsidiary",
    "REE": "conglomerate", "LAS": "self-mined apatite, NPK: no mapped input",
    "BFC": "NPK blender: no mapped input in approved draft", "SFG": "NPK blender: no mapped input in approved draft",
}
FX_CONVERT = True   # mọi giá Pink Sheet (USD) quy đổi VND: Δln P^VND = Δln P^USD + Δln e (bản chốt mục 2)


def members() -> dict[str, str]:
    """mã -> nhóm con."""
    return {s: g for g, d in GROUPS.items() for s in d["members"]}
