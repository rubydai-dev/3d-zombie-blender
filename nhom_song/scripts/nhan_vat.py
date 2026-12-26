"""CHỈNH Ở ĐÂY: thông số của 3 nhân vật. Mục 'LR:' áp cho cả hai bên mặt/người."""
RACE = dict(asian=0.96, caucasian=0.02, african=0.02)
VN = {  # nét chung
    "LR:eyes/eye-epicanthus-in": 0.45, "nose/nose-width3-incr": 0.25, "nose/nose-scale-depth-decr": 0.15,
    "LR:eyes/eye-scale-incr": 0.28, "mouth/mouth-upperlip-volume-decr": 0.55, "mouth/mouth-upperlip-height-decr": 0.40, "mouth/mouth-lowerlip-height-decr": 0.30,
    "mouth/mouth-scale-horiz-incr": 0.22, "eyebrows/eyebrows-trans-down": 0.15,
}

CHARS = {
    # Bên trái ảnh: 21 tuổi, to con, tóc húi cua, áo field jacket xanh rêu, súng trường
    "to_con": dict(
        macro=dict(gender=1.0, age=0.46, muscle=0.78, weight=0.93, proportions=0.60, height=0.665, cupsize=0.5, firmness=0.5, race=RACE),
        face={**VN, "head/head-round": 0.45, "head/head-square": 0.25, "head/head-fat-incr": 0.30, "LR:cheek/cheek-volume-incr": 0.35,
              "LR:cheek/cheek-bones-incr": 0.25, "chin/chin-width-incr": 0.35, "chin/chin-bones-incr": 0.2, "neck/neck-scale-horiz-incr": 0.35,
              "LR:eyes/eye-eyefold-down": 0.25, "nose/nose-scale-horiz-incr": 0.30, "nose/nose-nostrils-width-incr": 0.25,
              
              "torso/torso-scale-horiz-incr": 0.20, "asym/asym-mouth-1-r": 0.25, "asym/asym-eye-1-l": 0.2, "asym/asym-nose-1-l": 0.2},
        brow_mesh="mindfront_eyebrows_05", tone=dict(sat=1.06, val=0.84, tint=(1.0, .95, .88)), beard=0.10,
        hair=dict(top=.013, side=.0055, spread=.25, lift=1.0, fringe=0, clump=.05, mess=.25, strands=70000, line=0), brow=1.15, stubble=0),
    # Ở giữa: đàn anh 25 tuổi, rắn rỏi, da rám nắng, ria mỏng, jacket nâu, katana
    "dan_anh": dict(
        macro=dict(gender=1.0, age=0.51, muscle=0.80, weight=0.47, proportions=0.62, height=0.55, cupsize=0.5, firmness=0.5, race=RACE),
        face={**VN, "head/head-oval": 0.20, "head/head-rectangular": 0.25, "head/head-fat-decr": 0.35, "LR:cheek/cheek-bones-incr": 0.55,
              "LR:cheek/cheek-volume-decr": 0.40, "chin/chin-bones-incr": 0.45, "chin/chin-width-incr": 0.25, "chin/chin-prominent-incr": 0.15,
              "LR:eyes/eye-height2-decr": 0.10, "LR:eyes/eye-bag-incr": 0.15, "nose/nose-scale-horiz-incr": 0.22,
              "mouth/mouth-scale-horiz-incr": 0.32, "mouth/mouth-laugh-lines-in": 0.15, "asym/asym-mouth-1-l": 0.25, "asym/asym-brown-1-l": 0.3, "asym/asym-jaw-1-r": 0.2},
        brow_mesh="mindfront_eyebrows_05", tone=dict(sat=1.08, val=0.66, tint=(1.0, .93, .84)), beard=0.55,
        hair=dict(top=.034, side=.0095, spread=.7, lift=.80, fringe=.25, clump=.40, mess=.38, strands=62000, line=0), brow=1.2, stubble=520),
    # Bên phải: 21 tuổi, mảnh khảnh, đeo kính, tóc mái, hoodie xanh navy, súng ngắn
    "deo_kinh": dict(
        macro=dict(gender=1.0, age=0.45, muscle=0.50, weight=0.38, proportions=0.58, height=0.615, cupsize=0.5, firmness=0.5, race=RACE),
        face={**VN, "head/head-oval": 0.45, "head/head-fat-decr": 0.25, "LR:cheek/cheek-volume-decr": 0.15, "chin/chin-width-decr": 0.40, "chin/chin-triangle": 0.45, "chin/chin-bones-incr": 0.2,
              "nose/nose-scale-horiz-decr": 0.05, "nose/nose-point-width-decr": 0.15,
              "neck/neck-scale-horiz-decr": 0.15, "asym/asym-mouth-1-r": 0.2, "asym/asym-eye-1-r": 0.2},
        brow_mesh="mindfront_eyebrows_05", tone=dict(sat=1.0, val=0.90, tint=(1.0, .955, .90)), beard=0.05,
        hair=dict(top=.076, side=.026, spread=1.0, lift=.30, fringe=1, clump=.55, mess=.40, strands=62000, line=-.002), brow=.95, stubble=0),
}
