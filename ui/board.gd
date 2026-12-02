# 盤の描画(仕様書 §9.1・画面設計書 §3・§8)。sim.snapshot() の中身を、キーごとの形で描くだけ(INV-1)。
# 虫の種類は形で分ける(ふつう = 丸、巣 = 白い点と太い縁、跳ぶ虫 = ひし形、予兆の先 = 橙の縁と切り欠き。NFR-11)。
# 外れの光・巣の震え・湧いた時の膨らみ・数字の段の入り方は、play が時刻(ms)を書き込み、ここで時刻から描く。
# v0.3.0: キーは題字と同じ角を切った形、刻印は Chakra Petch。外れの×は線 2 本で描く(記号の字を使わない)。
extends Control

const B := preload("res://core/balance.gd")
const S := preload("res://core/strings.gd")
const Sim := preload("res://core/sim.gd")
const Layout := preload("res://core/layout.gd")
const Kit := preload("res://ui/kit.gd")

const CAPS := {Sim.CLEAN: "cap-clean", Sim.BUG: "cap-bug", Sim.NEST: "cap-nest", Sim.JUMPER: "cap-jumper"}  # 状態 → 立体のキーの絵

var snap: Dictionary = {}
var reduce_flash := false
var show_locked := true  # 解放前の数字の段を枠で出すか(タイトルの薄い盤は出さない)
var miss_at: Array[int] = []
var hit_at: Array[int] = []
var spawn_at: Array[int] = []
var unlock_at := -100000
var now_ms := 0  # 描く時刻(テストが固定できるように持つ)
var draws := 0  # 描いた回数(smoke が読む)

var _sb := {}


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	for i in Layout.COUNT:
		miss_at.append(-100000)
		hit_at.append(-100000)
		spawn_at.append(-100000)
	_sb["clean"] = Kit.cut_box(Kit.C_KEY, Kit.C_RULE, 1, 12)
	_sb["bug"] = Kit.cut_box(Kit.C_BUG, Kit.C_BUG, 0, 12)
	_sb["nest"] = Kit.cut_box(Kit.C_NEST, Kit.C_WHITE, 4, 12)
	_sb["jumper"] = Kit.cut_box(Kit.C_JUMPER, Kit.C_JUMPER, 0, 12)
	_sb["locked"] = Kit.cut_box(Color(0, 0, 0, 0), Kit.C_RULE, 2, 12)
	_sb["nest_rim"] = Kit.cut_box(Color(0, 0, 0, 0), Kit.C_WHITE, 4, 12)  # 立体のキーの上に巣の白い縁だけ重ねる


# タイトルに薄く出す盤(段 1〜3、F だけ赤い)。
static func title_snap() -> Dictionary:
	var st: Array[int] = []
	var act: Array[bool] = []
	var tg: Array[int] = []
	var hp: Array[int] = []
	for i in Layout.COUNT:
		st.append(Sim.BUG if i == Sim.K_F else Sim.CLEAN)
		act.append(Layout.row_of(i) != Layout.DIGIT_ROW)
		tg.append(-1)
		hp.append(1 if i == Sim.K_F else 0)
	return {"state": st, "active": act, "target": tg, "hp": hp, "spread_left": tg.duplicate()}


func center(i: int) -> Vector2:
	return Layout.key_rect(i).get_center()


@warning_ignore("integer_division")
func _draw() -> void:
	draws += 1
	if snap.is_empty():
		return
	var now := now_ms if now_ms > 0 else Time.get_ticks_msec()
	var states: Array = snap["state"]
	var active: Array = snap["active"]
	var targets: Array = snap["target"]
	var warned := {}
	for i in Layout.COUNT:
		if int(targets[i]) >= 0:
			warned[int(targets[i])] = i
	var rects: Array[Rect2] = []
	for i in Layout.COUNT:
		rects.append(_key_rect(i, now, active[i], states[i]))
	# 立体のキーが盤の奥へ落とす影(キーより先に全部描くので、隣のキーの上には出ない)
	for i in Layout.COUNT:
		if active[i]:
			var tex := Kit.art(CAPS[states[i]])
			if tex != null:
				draw_texture_rect(tex, Rect2(rects[i].position + Kit.SHADOW_OFF, rects[i].size), false, Kit.SHADOW)
	for i in Layout.COUNT:
		var r := rects[i]
		if not active[i]:
			if not show_locked:
				continue
			_sb["locked"].draw(get_canvas_item(), r)
			_label(i, r, Color(Kit.C_KEY_TEXT, 0.3), 30)
			continue
		var st: int = states[i]
		match st:
			Sim.CLEAN:
				_cap(st, r, "clean")
				_label(i, r, Kit.C_KEY_TEXT, 34)
			# 虫のキーも刻印は clean と同じ大きさ・位置(押すキーを探す字なので一番読めるように)。種類の印は左上と上の縁に小さく
			Sim.BUG:
				_cap(st, r, "bug")
				draw_circle(r.position + Vector2(17, 17), 8, Kit.C_BG, true, -1.0, true)
				_label(i, r, Kit.C_BG, 34)
			Sim.NEST:
				_cap(st, r, "nest")
				if Kit.art(CAPS[st]) != null:
					_sb["nest_rim"].draw(get_canvas_item(), r)
				var n := int(snap["hp"][i])
				for k in n:
					draw_circle(Vector2(r.get_center().x + (k - (n - 1) / 2.0) * 16, r.position.y + 16), 5, Kit.C_WHITE, true, -1.0, true)
				_label(i, r, Kit.C_WHITE, 34)
			Sim.JUMPER:
				_cap(st, r, "jumper")
				var c := r.position + Vector2(18, 18)
				draw_colored_polygon(PackedVector2Array([c + Vector2(0, -10), c + Vector2(9, 0), c + Vector2(0, 10), c + Vector2(-9, 0)]), Kit.C_BG)
				_label(i, r, Kit.C_BG, 34)
		if warned.has(i):
			_warn_target(r, now)
		var m := now - miss_at[i]
		if m >= 0 and m < B.MISS_MS:
			var a := (B.REDUCED_FLASH_ALPHA if reduce_flash else 0.85) * (1.0 - float(m) / B.MISS_MS)
			draw_rect(r, Color(Kit.C_WHITE, a))
			var xc := Kit.C_TEXT if reduce_flash else Color(Kit.C_BG, 0.9)  # 点滅を弱めると光が薄いので、×は明るい線で
			var c := r.get_center()
			draw_line(c + Vector2(-20, -20), c + Vector2(20, 20), xc, 8.0, true)
			draw_line(c + Vector2(20, -20), c + Vector2(-20, 20), xc, 8.0, true)
	for t: int in warned.keys():
		_arrow(warned[t], t)


# キー i を描く四角(数字の段が上から入る・巣が震える・湧くと膨らむ を含む)。
@warning_ignore("integer_division")
func _key_rect(i: int, now: int, is_active: bool, st: int) -> Rect2:
	var r := Layout.key_rect(i)
	if Layout.row_of(i) == Layout.DIGIT_ROW:
		var t := float(now - unlock_at) / B.UNLOCK_SLIDE_MS
		if t >= 0.0 and t < 1.0:
			r.position.y -= (1.0 - t) * B.UNLOCK_SLIDE_PX  # 上から入る(上の棒には重ならない幅だけ)
	if not is_active:
		return r
	var hit := now - hit_at[i]
	if st == Sim.NEST and hit >= 0 and hit < B.NEST_HIT_MS:
		r.position.x += 4.0 if (hit / 20) % 2 == 0 else -4.0  # 巣が震える
	var sp := now - spawn_at[i]
	if st != Sim.CLEAN and sp >= 0 and sp < B.SPAWN_MS:
		r = r.grow(-B.CAP_PX * 0.2 * (1.0 - float(sp) / B.SPAWN_MS))  # 湧くと膨らむ
	return r


# キーの面: 立体のキーキャップの絵(v0.4.0)。絵が無ければ今までの角を切った箱。
func _cap(st: int, r: Rect2, box: String) -> void:
	var tex := Kit.art(CAPS[st])
	if tex != null:
		draw_texture_rect(tex, r, false)
	else:
		_sb[box].draw(get_canvas_item(), r)


func _label(i: int, r: Rect2, color: Color, size: int) -> void:
	draw_string(Kit.num_font(), Vector2(r.position.x, r.get_center().y + size * 0.36), Layout.LABELS[i], HORIZONTAL_ALIGNMENT_CENTER, r.size.x, size, color)


# 予兆の先: 橙の縁が脈打ち(60 tick = 500 ms で 1 回)、上の縁の真ん中に三角の切り欠き。
func _warn_target(r: Rect2, now: int) -> void:
	var pulse := 0.55 + 0.45 * absf(fmod(now / 250.0, 2.0) - 1.0)
	var c := Color(Kit.C_WARN, pulse)
	draw_rect(r, Color(Kit.C_WARN, B.WARN_FILL_ALPHA * pulse))  # 中も薄く橙にして、どのキーが危ないかを遠目でも分かるように
	draw_rect(r.grow(-1.5), c, false, 3.0, true)
	var top := Vector2(r.get_center().x, r.position.y)
	draw_colored_polygon(PackedVector2Array([top + Vector2(-9, -1), top + Vector2(9, -1), top + Vector2(0, 10)]), c)


# 元から先への矢印(四角の縁から縁まで)。
func _arrow(from: int, to: int) -> void:
	var a := center(from)
	var b := center(to)
	var d := (b - a).normalized()
	var p0 := a + d * 30
	var p1 := b - d * 40
	draw_line(p0, p1, Kit.C_WARN, 4.0, true)
	var n := Vector2(-d.y, d.x)
	draw_colored_polygon(PackedVector2Array([p1 + d * 14, p1 + n * 9, p1 - n * 9]), Kit.C_WARN)
