# @name Arcade
# @desc 5-in-1 Puzzle Arcade (52x16): Simon, Sideways Tetris, Puzzle Snake, Mastermind, Binary Lockpick
# @author Assistant
# @version 2.0

class AwtrixArcade
    var mode        # -1 = menu, 0..4 = active game
    var menu_idx
    var tick
    var rng
    var btn_l
    var btn_r
    var btn_m_at
    var last_input_at
    var rot_paused
    var is_active
    var exit_confirm

    var mm_colors
    var tetro_colors

    # --- High Score state ---
    var hs_list       # list of 5 maps: {"name": "---", "score": 0}
    var hs_active     # bool: entering initials
    var hs_game       # 0..4
    var hs_score
    var hs_chars      # [0..25, 0..25, 0..25]
    var hs_slot       # 0..2
    var hs_alpha

    # --- Simon state ---
    var simon_seq
    var simon_idx
    var simon_phase   # 0=idle, 1=show, 2=input, 3=over
    var simon_lit
    var simon_timer
    var simon_show_i
    var simon_show_on
    var simon_3btn

    # --- Tetris state (40x16 well) ---
    var tet_board
    var tet_blocks    # flat list of [x, y, col] for fast rendering
    var tet_px
    var tet_py
    var tet_cells
    var tet_col
    var tet_next
    var tet_lines
    var tet_over
    var tet_timer

    # --- Snake state (36x16 maze) ---
    var snk_lvl
    var snk_body
    var snk_dir
    var snk_ndir
    var snk_walls
    var snk_apples
    var snk_state     # 0=play, 1=win, 2=dead
    var snk_timer

    # --- Mastermind state ---
    var mm_secret
    var mm_guesses
    var mm_cur
    var mm_slot
    var mm_state      # 0=play, 1=win, 2=lose

    # --- Lockpick state ---
    var lp_target
    var lp_cur
    var lp_moves
    var lp_won

    def rand_int(n)
        self.rng = (self.rng * 1103515245 + 12345) & 0x7FFFFFFF
        return (self.rng >> 16) % n
    end

    def play_tone(rtttl)
        try
            sound.play({'rtttl': rtttl})
        except ..
        end
    end

    def init()
        self.mode = -1
        self.menu_idx = 0
        self.tick = 0
        self.rng = 1234567 + (now_ms() & 0xFFFF)
        self.btn_l = false
        self.btn_r = false
        self.btn_m_at = 0
        self.last_input_at = now_ms()
        self.rot_paused = false
        self.is_active = false
        self.exit_confirm = false

        self.mm_colors = [0xEF4444, 0x22C55E, 0x3B82F6, 0xEAB308, 0x06B6D4, 0xD946EF]
        self.tetro_colors = [0x06B6D4, 0xEAB308, 0xA855F7, 0x22C55E, 0xEF4444, 0x3B82F6, 0xF97316]

        self.simon_init()
        self.tet_init()
        self.snk_init(0)
        self.mm_init()
        self.lp_init()
        self.hs_init()
    end

    def hs_init()
        self.hs_alpha = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        self.hs_active = false
        self.hs_game = 0
        self.hs_score = 0
        self.hs_chars = [0, 0, 0]
        self.hs_slot = 0
        self.hs_list = []
        for i : 0..4
            var saved = nil
            try saved = store.get("hs_" + str(i), nil) except .. end
            if saved != nil && saved.contains("name") && saved.contains("score")
                self.hs_list.push(saved)
            else
                self.hs_list.push({"name": "---", "score": 0})
            end
        end
    end

    def hs_check(g_idx, score)
        if score <= 0 return false end
        var cur = self.hs_list[g_idx]["score"]
        # Games 3 (Mastermind) & 4 (Lockpick): lower is better
        var is_best = (g_idx == 3 || g_idx == 4) ? (cur == 0 || score < cur) : (score > cur)
        if !is_best return false end
        self.hs_active = true
        self.hs_game = g_idx
        self.hs_score = score
        self.hs_slot = 0
        self.play_tone("hi:d=8,o=5,b=240:c,e,g,c6")
        return true
    end

    def hs_save()
        var name = self.hs_alpha[self.hs_chars[0]] + self.hs_alpha[self.hs_chars[1]] + self.hs_alpha[self.hs_chars[2]]
        var entry = {"name": name, "score": self.hs_score}
        self.hs_list[self.hs_game] = entry
        try store.set("hs_" + str(self.hs_game), entry) except .. end
        self.hs_active = false
        self.play_tone("sv:d=8,o=5,b=220:g,c6")
    end

    def hs_input(act)
        if act == "B"
            self.hs_active = false
            return
        elif act == "UP" || act == "BTN_RIGHT"
            self.hs_chars[self.hs_slot] = (self.hs_chars[self.hs_slot] + 1) % 26
            self.play_tone("c:d=32,o=5,b=240:e")
        elif act == "DOWN" || act == "BTN_LEFT"
            self.hs_chars[self.hs_slot] = (self.hs_chars[self.hs_slot] + 25) % 26
            self.play_tone("c:d=32,o=5,b=240:c")
        elif act == "LEFT"
            self.hs_slot = (self.hs_slot + 2) % 3
        elif act == "RIGHT"
            self.hs_slot = (self.hs_slot + 1) % 3
        elif act == "A"
            self.hs_save()
        elif act == "BTN_MID"
            if self.hs_slot < 2
                self.hs_slot += 1
            else
                self.hs_save()
            end
        end
    end

    def hs_draw()
        text(2, 6, "NEW HI " + str(self.hs_score), 0xFACC15)
        var blink = ((self.tick / 10) % 2) == 0
        for i : 0..2
            var x = 14 + i * 9
            var ch = self.hs_alpha[self.hs_chars[i]]
            var col = (i == self.hs_slot) ? 0x38BDF8 : 0xFFFFFF
            text(x, 13, ch, col)
            if i == self.hs_slot && blink
                rect_fill(x, 15, 4, 1, 0x38BDF8)
            end
        end
    end

    def setup()
        mqtt.subscribe("awtrixNG/harmony/button", / t, p -> self.on_harmony(p))
        mqtt.subscribe("awtrix_arcade/input", / t, p -> self.on_action(str(p)))
        mqtt.subscribe("awtrixNG/state/buttons/left", / t, p -> self.on_phys("BTN_LEFT", p))
        mqtt.subscribe("awtrixNG/state/buttons/select", / t, p -> self.on_phys("BTN_MID", p))
        mqtt.subscribe("awtrixNG/state/buttons/right", / t, p -> self.on_phys("BTN_RIGHT", p))
    end

    def on_phys(btn, payload)
        if payload == nil return end
        var down = (str(payload) == "1")
        if btn == "BTN_LEFT" self.btn_l = down
        elif btn == "BTN_RIGHT" self.btn_r = down
        elif btn == "BTN_MID" self.btn_m_at = down ? now_ms() : 0
        end

        if down
            if self.btn_l && self.btn_r
                self.on_action("MENU")
                return
            end
            self.on_action(btn)
        end
    end

    def on_show()
        self.is_active = true
        self.exit_confirm = false
        self.last_input_at = now_ms()
        self.rot_paused = false
    end

    def on_hide()
        self.is_active = false
        self.exit_confirm = false
        self.rot_paused = false
    end

    def on_harmony(payload)
        if payload == nil return end
        var b = str(payload)
        if b == "DirectionUp" || b == "Up" || b == "UP" self.on_action("UP")
        elif b == "DirectionDown" || b == "Down" || b == "DOWN" self.on_action("DOWN")
        elif b == "DirectionLeft" || b == "Left" || b == "LEFT" self.on_action("LEFT")
        elif b == "DirectionRight" || b == "Right" || b == "RIGHT" self.on_action("RIGHT")
        elif b == "OK" || b == "Select" || b == "Play" || b == "A" || b == "a" self.on_action("A")
        elif b == "Back" || b == "Return" || b == "Exit" || b == "B" || b == "b" self.on_action("B")
        elif b == "Menu" || b == "Home" || b == "Info" || b == "Pause" || b == "+" || b == "Plus" || b == "Start" self.on_action("MENU")
        elif b == "-" || b == "Minus" || b == "MINUS" self.on_action("EXIT_PROMPT")
        end
    end

    def exit_to_rotation()
        self.exit_confirm = false
        self.mode = -1
        self.is_active = false
        self.rot_paused = false
        try
            rotation.resume()
            rotation.next()
        except ..
        end
    end

    def on_action(act)
        if !self.is_active return end
        self.last_input_at = now_ms()
        if !self.rot_paused
            self.rot_paused = true
            try rotation.pause() except .. end
        end

        if self.exit_confirm
            if act == "A" || act == "BTN_MID"
                if self.exit_confirm == 2
                    self.exit_confirm = 0
                    self.mode = -1
                else
                    self.exit_to_rotation()
                end
            elif act == "B" || act == "BTN_LEFT" || act == "BTN_RIGHT" || act == "EXIT_PROMPT" || act == "MENU"
                self.exit_confirm = 0
            end
            return
        end

        if act == "EXIT_PROMPT" || act == "-" || act == "Minus"
            self.exit_confirm = 1
            self.play_tone("q:d=32,o=5,b=240:g")
            return
        end
        if act == "MENU"
            if self.mode != -1
                self.exit_confirm = 2
                self.play_tone("q:d=32,o=5,b=240:g")
            else
                self.exit_confirm = 1
                self.play_tone("q:d=32,o=5,b=240:g")
            end
            return
        end
        if self.hs_active
            self.hs_input(act)
            return
        end

        if self.mode == -1
            if act == "LEFT" || act == "UP" || act == "BTN_LEFT"
                self.menu_idx = (self.menu_idx + 4) % 5
            elif act == "RIGHT" || act == "DOWN" || act == "BTN_RIGHT"
                self.menu_idx = (self.menu_idx + 1) % 5
            elif act == "A" || act == "BTN_MID"
                self.mode = self.menu_idx
                if self.mode == 0 self.simon_init()
                elif self.mode == 1 self.tet_init()
                elif self.mode == 2 self.snk_init(0)
                elif self.mode == 3 self.mm_init()
                elif self.mode == 4 self.lp_init()
                end
                self.play_tone("go:d=16,o=5,b=200:c,e,g")
            end
        elif self.mode == 0
            self.simon_input(act)
        elif self.mode == 1
            self.tet_input(act)
        elif self.mode == 2
            self.snk_input(act)
        elif self.mode == 3
            self.mm_input(act)
        elif self.mode == 4
            self.lp_input(act)
        end
    end

    # =========================================================================
    # Game 0: Simon (52x16)
    # =========================================================================
    def simon_init()
        self.simon_seq = []
        self.simon_idx = 0
        self.simon_phase = 0
        self.simon_lit = -1
        self.simon_timer = 0
        self.simon_show_i = 0
        self.simon_show_on = false
        self.simon_3btn = false
    end

    def simon_start(use_3btn)
        self.simon_3btn = use_3btn
        var n = use_3btn ? 3 : 4
        self.simon_seq = [self.rand_int(n)]
        self.simon_phase = 1
        self.simon_show_i = 0
        self.simon_show_on = false
        self.simon_lit = -1
        self.simon_timer = 10
    end

    def simon_input(act)
        if self.simon_phase == 0 || self.simon_phase == 3
            if act == "BTN_LEFT" || act == "BTN_MID" || act == "BTN_RIGHT"
                self.simon_start(true)
            elif act == "A" || act == "UP" || act == "DOWN" || act == "LEFT" || act == "RIGHT"
                self.simon_start(false)
            end
            return
        end
        if self.simon_phase != 2 return end

        var pad = -1
        if self.simon_3btn
            if act == "BTN_LEFT" pad = 0
            elif act == "BTN_MID" pad = 1
            elif act == "BTN_RIGHT" pad = 2
            end
        else
            if act == "LEFT" pad = 0
            elif act == "UP" pad = 1
            elif act == "DOWN" pad = 2
            elif act == "RIGHT" pad = 3
            end
        end
        if pad == -1 return end

        var tones = ["s1:d=8,o=5,b=240:c", "s2:d=8,o=5,b=240:e", "s3:d=8,o=5,b=240:g", "s4:d=8,o=6,b=240:c"]
        self.simon_lit = pad
        self.simon_timer = 7
        if pad == self.simon_seq[self.simon_idx]
            self.play_tone(tones[pad])
            self.simon_idx += 1
            if self.simon_idx >= self.simon_seq.size()
                var n = self.simon_3btn ? 3 : 4
                self.simon_seq.push(self.rand_int(n))
                self.simon_phase = 1
                self.simon_show_i = 0
                self.simon_show_on = false
                self.simon_timer = 18
            end
        else
            self.play_tone("fail:d=4,o=4,b=180:c")
            self.simon_phase = 3
            self.hs_check(0, self.simon_seq.size() - 1)
        end
    end

    def simon_update()
        var tones = ["s1:d=8,o=5,b=240:c", "s2:d=8,o=5,b=240:e", "s3:d=8,o=5,b=240:g", "s4:d=8,o=6,b=240:c"]
        if self.simon_phase == 2 && self.simon_lit != -1
            self.simon_timer -= 1
            if self.simon_timer <= 0 self.simon_lit = -1 end
        elif self.simon_phase == 1
            self.simon_timer -= 1
            if self.simon_timer > 0 return end
            if self.simon_show_on
                self.simon_lit = -1
                self.simon_show_on = false
                self.simon_show_i += 1
                self.simon_timer = 6
            elif self.simon_show_i >= self.simon_seq.size()
                self.simon_lit = -1
                self.simon_phase = 2
                self.simon_idx = 0
            else
                self.simon_lit = self.simon_seq[self.simon_show_i]
                self.simon_show_on = true
                self.play_tone(tones[self.simon_lit])
                self.simon_timer = 14
            end
        end
    end

    def simon_draw()
        var on_cols = [0xEF4444, 0x22C55E, 0x3B82F6, 0xEAB308]
        var off_cols = [0x450A0A, 0x052E16, 0x172554, 0x422006]
        if self.simon_3btn
            for i : 0..2
                var col = (self.simon_lit == i) ? on_cols[i] : off_cols[i]
                rect_fill(3 + i * 16, 2, 14, 12, col)
            end
        else
            # Cross / D-Pad layout: 0=Left, 1=Up, 2=Down, 3=Right
            rect_fill(4, 3, 12, 10, (self.simon_lit == 0) ? on_cols[0] : off_cols[0])
            rect_fill(20, 0, 12, 7, (self.simon_lit == 1) ? on_cols[1] : off_cols[1])
            rect_fill(20, 9, 12, 7, (self.simon_lit == 2) ? on_cols[2] : off_cols[2])
            rect_fill(36, 3, 12, 10, (self.simon_lit == 3) ? on_cols[3] : off_cols[3])
        end
        if self.simon_phase == 0
            text(16, 10, "SIMON", 0xFFFFFF)
        elif self.simon_phase == 3
            text(10, 10, "ROUND " + str(self.simon_seq.size() - 1), 0xFFFFFF)
        elif self.simon_phase == 2
            text(1, 5, "R" + str(self.simon_seq.size()), 0x94A3B8)
        end
    end

    # =========================================================================
    # Game 1: Sideways Tetris (40x16 Well, Gravity Right -> Left)
    # =========================================================================
    def tet_shape(idx)
        if idx == 0 return [[0,0],[0,1],[0,2],[0,3]]
        elif idx == 1 return [[0,0],[1,0],[0,1],[1,1]]
        elif idx == 2 return [[0,0],[0,1],[0,2],[1,1]]
        elif idx == 3 return [[0,0],[0,1],[1,1],[1,2]]
        elif idx == 4 return [[1,0],[1,1],[0,1],[0,2]]
        elif idx == 5 return [[0,0],[0,1],[0,2],[1,0]]
        else return [[0,0],[0,1],[0,2],[1,2]]
        end
    end

    def tet_init()
        self.tet_board = []
        for y : 0..15
            var row = []
            for x : 0..39 row.push(0) end
            self.tet_board.push(row)
        end
        self.tet_blocks = []
        self.tet_lines = 0
        self.tet_over = false
        self.tet_timer = 0
        self.tet_next = self.rand_int(7)
        self.tet_spawn()
    end

    def tet_rebuild_blocks()
        self.tet_blocks = []
        for y : 0..15
            var row = self.tet_board[y]
            for x : 0..39
                var c = row[x]
                if c != 0 self.tet_blocks.push([x, y, c]) end
            end
        end
    end

    def tet_spawn()
        var idx = self.tet_next
        self.tet_next = self.rand_int(7)
        self.tet_col = self.tetro_colors[idx]
        self.tet_cells = self.tet_shape(idx)
        self.tet_px = 38
        self.tet_py = 6
        if self.tet_collides(self.tet_px, self.tet_py, self.tet_cells)
            self.tet_over = true
            self.play_tone("over:d=4,o=4,b=160:g,c")
            self.hs_check(1, self.tet_lines)
        end
    end

    def tet_collides(px, py, cells)
        for c : cells
            var x = px + c[0]
            var y = py + c[1]
            if x < 0 || y < 0 || y >= 16 return true end
            if x < 40 && self.tet_board[y][x] != 0 return true end
        end
        return false
    end

    def tet_rotate()
        var rot = []
        var min_x = 99
        var min_y = 99
        for c : self.tet_cells
            var rx = -c[1]
            var ry = c[0]
            if rx < min_x min_x = rx end
            if ry < min_y min_y = ry end
            rot.push([rx, ry])
        end
        var norm = []
        for c : rot norm.push([c[0] - min_x, c[1] - min_y]) end
        for dy : [0, -1, 1, -2, 2]
            if !self.tet_collides(self.tet_px, self.tet_py + dy, norm)
                self.tet_cells = norm
                self.tet_py += dy
                return
            end
        end
    end

    def tet_lock()
        for c : self.tet_cells
            var x = self.tet_px + c[0]
            var y = self.tet_py + c[1]
            if x >= 0 && x < 40 && y >= 0 && y < 16
                self.tet_board[y][x] = self.tet_col
            end
        end
        var x = 0
        var cleared = 0
        while x < 40
            var full = true
            for y : 0..15
                if self.tet_board[y][x] == 0 full = false end
            end
            if full
                cleared += 1
                self.tet_lines += 1
                for y : 0..15
                    for sx : x..38
                        self.tet_board[y][sx] = self.tet_board[y][sx + 1]
                    end
                    self.tet_board[y][39] = 0
                end
            else
                x += 1
            end
        end
        if cleared > 0 self.play_tone("line:d=8,o=5,b=220:c,e,g") end
        self.tet_rebuild_blocks()
        self.tet_spawn()
    end

    def tet_input(act)
        if self.tet_over
            if act == "A" || act == "B" || act == "BTN_MID" self.tet_init() end
            return
        end
        if (act == "UP" || act == "BTN_LEFT") && !self.tet_collides(self.tet_px, self.tet_py - 1, self.tet_cells)
            self.tet_py -= 1
        elif (act == "DOWN" || act == "BTN_RIGHT") && !self.tet_collides(self.tet_px, self.tet_py + 1, self.tet_cells)
            self.tet_py += 1
        elif act == "LEFT"
            if !self.tet_collides(self.tet_px - 1, self.tet_py, self.tet_cells) self.tet_px -= 1
            else self.tet_lock() end
        elif act == "A" || act == "RIGHT" || act == "BTN_MID"
            self.tet_rotate()
        elif act == "B"
            while !self.tet_collides(self.tet_px - 1, self.tet_py, self.tet_cells)
                self.tet_px -= 1
            end
            self.tet_lock()
        end
    end

    def tet_update()
        if self.tet_over return end
        self.tet_timer += 1
        var spd = 22 - self.tet_lines
        if spd < 8 spd = 8 end
        if self.tet_timer >= spd
            self.tet_timer = 0
            if !self.tet_collides(self.tet_px - 1, self.tet_py, self.tet_cells)
                self.tet_px -= 1
            else
                self.tet_lock()
            end
        end
    end

    def tet_draw()
        rect_fill(0, 0, 40, 16, 0x0A0C12)
        for b : self.tet_blocks
            pixel(b[0], b[1], b[2])
        end
        if !self.tet_over
            for c : self.tet_cells
                pixel(self.tet_px + c[0], self.tet_py + c[1], self.tet_col)
            end
        else
            text(8, 10, "GAME OVER", 0xEF4444)
        end
        rect_fill(40, 0, 1, 16, 0x262B38)
        var nc = self.tetro_colors[self.tet_next]
        for c : self.tet_shape(self.tet_next)
            rect_fill(44 + c[0] * 2, 1 + c[1] * 2, 2, 2, nc)
        end
        text(42, 14, str(self.tet_lines), 0x22C55E)
    end

    # =========================================================================
    # Game 2: Auto-Moving Maze Snake (36x16 Maze)
    # =========================================================================
    def snk_init(lvl)
        self.snk_lvl = lvl % 4
        self.snk_state = 0
        self.snk_timer = 0
        self.snk_walls = []
        if self.snk_lvl == 0
            self.snk_body = [[4,7],[3,7],[2,7]]
            self.snk_dir = [1, 0]
            for y : 0..5 self.snk_walls.push([11, y]) end
            for y : 10..15 self.snk_walls.push([11, y]) end
            for y : 4..11 self.snk_walls.push([23, y]) end
            self.snk_apples = [[6,2],[17,13],[29,3],[32,12]]
        elif self.snk_lvl == 1
            self.snk_body = [[2,2],[1,2]]
            self.snk_dir = [1, 0]
            for y : 0..8 self.snk_walls.push([9, y]) end
            for y : 7..15 self.snk_walls.push([18, y]) end
            for y : 0..9 self.snk_walls.push([27, y]) end
            self.snk_apples = [[4,13],[13,2],[22,13],[32,4],[33,13]]
        elif self.snk_lvl == 2
            self.snk_body = [[18,8],[18,9],[18,10]]
            self.snk_dir = [0, -1]
            for x : 8..15 self.snk_walls.push([x, 4]) end
            for x : 20..27 self.snk_walls.push([x, 4]) end
            for x : 8..15 self.snk_walls.push([x, 11]) end
            for x : 20..27 self.snk_walls.push([x, 11]) end
            self.snk_apples = [[3,2],[32,2],[3,13],[32,13],[18,1]]
        else
            self.snk_body = [[2,8],[1,8]]
            self.snk_dir = [1, 0]
            for y : 0..6 self.snk_walls.push([8, y]) end
            for y : 9..15 self.snk_walls.push([8, y]) end
            for y : 3..12 self.snk_walls.push([17, y]) end
            for y : 0..6 self.snk_walls.push([26, y]) end
            for y : 9..15 self.snk_walls.push([26, y]) end
            self.snk_apples = [[4,2],[12,13],[21,2],[22,13],[32,4],[32,12]]
        end
        self.snk_ndir = [self.snk_dir[0], self.snk_dir[1]]
    end

    def snk_input(act)
        if self.snk_state == 1 && (act == "A" || act == "B")
            self.snk_init(self.snk_lvl + 1)
            return
        elif self.snk_state == 2 && (act == "A" || act == "B")
            self.snk_init(self.snk_lvl)
            return
        end
        if act == "B" self.snk_init(self.snk_lvl) return end
        if self.snk_state != 0 return end

        var dx = 0
        var dy = 0
        if act == "UP" dy = -1
        elif act == "DOWN" dy = 1
        elif act == "LEFT" dx = -1
        elif act == "RIGHT" dx = 1
        else return end

        if dx != -self.snk_dir[0] || dy != -self.snk_dir[1]
            self.snk_ndir = [dx, dy]
        end
    end

    def snk_update()
        if self.snk_state != 0 return end
        self.snk_timer += 1
        var spd = 9 - self.snk_lvl
        if spd < 5 spd = 5 end
        if self.snk_timer < spd return end
        self.snk_timer = 0

        self.snk_dir = [self.snk_ndir[0], self.snk_ndir[1]]
        var nx = self.snk_body[0][0] + self.snk_dir[0]
        var ny = self.snk_body[0][1] + self.snk_dir[1]

        if nx < 0 || nx >= 36 || ny < 0 || ny >= 16
            self.snk_state = 2
            self.play_tone("rip:d=4,o=4,b=160:c")
            return
        end
        for w : self.snk_walls
            if w[0] == nx && w[1] == ny
                self.snk_state = 2
                self.play_tone("rip:d=4,o=4,b=160:c")
                return
            end
        end

        var apple_i = -1
        for i : 0..self.snk_apples.size() - 1
            if self.snk_apples[i][0] == nx && self.snk_apples[i][1] == ny
                apple_i = i
            end
        end

        var check_n = (apple_i != -1) ? self.snk_body.size() : (self.snk_body.size() - 1)
        for i : 0..check_n - 1
            if self.snk_body[i][0] == nx && self.snk_body[i][1] == ny
                self.snk_state = 2
                self.play_tone("rip:d=4,o=4,b=160:c")
                return
            end
        end

        var next_body = [[nx, ny]]
        for b : self.snk_body next_body.push(b) end
        if apple_i != -1
            self.snk_apples.remove(apple_i)
            if self.snk_apples.size() == 0
                self.snk_state = 1
                self.play_tone("win:d=8,o=5,b=220:c,e,g,c6")
                self.hs_check(2, self.snk_lvl + 1)
            else
                self.play_tone("eat:d=16,o=5,b=240:g")
            end
        else
            next_body.pop()
        end
        self.snk_body = next_body
    end

    def snk_draw()
        rect_fill(0, 0, 36, 16, 0x10131C)
        for w : self.snk_walls pixel(w[0], w[1], 0x475569) end
        var pulse = ((self.tick / 10) % 2) == 0
        for a : self.snk_apples pixel(a[0], a[1], pulse ? 0xEF4444 : 0xF97316) end
        for i : 0..self.snk_body.size() - 1
            var b = self.snk_body[i]
            var col = (self.snk_state == 2) ? 0xEF4444 : (i == 0 ? 0x38BDF8 : 0x22C55E)
            pixel(b[0], b[1], col)
        end
        rect_fill(36, 0, 1, 16, 0x262B38)
        if self.snk_state == 1
            text(39, 9, "WIN", 0x22C55E)
        elif self.snk_state == 2
            text(39, 9, "RIP", 0xEF4444)
        else
            text(39, 6, "L" + str(self.snk_lvl + 1), 0x94A3B8)
            for i : 0..self.snk_apples.size() - 1
                var ax = 38 + (i % 3) * 4
                var ay = 10 + int(i / 3) * 3
                rect_fill(ax, ay, 2, 2, 0xEF4444)
            end
        end
    end

    # =========================================================================
    # Game 3: Mastermind (52x16: Left Active Input, Right 8-Guess History)
    # =========================================================================
    def mm_init()
        self.mm_secret = [self.rand_int(6), self.rand_int(6), self.rand_int(6), self.rand_int(6)]
        self.mm_guesses = []
        self.mm_cur = [0, 1, 2, 3]
        self.mm_slot = 0
        self.mm_state = 0
    end

    def mm_submit()
        var exact = 0
        var partial = 0
        var s_rem = []
        var g_rem = []
        for i : 0..3
            if self.mm_cur[i] == self.mm_secret[i]
                exact += 1
            else
                s_rem.push(self.mm_secret[i])
                g_rem.push(self.mm_cur[i])
            end
        end
        for g : g_rem
            var found = -1
            for j : 0..s_rem.size() - 1
                if s_rem[j] == g && found == -1 found = j end
            end
            if found != -1
                partial += 1
                s_rem.remove(found)
            end
        end
        self.mm_guesses.push([[self.mm_cur[0], self.mm_cur[1], self.mm_cur[2], self.mm_cur[3]], exact, partial])
        if exact == 4
            self.mm_state = 1
            self.play_tone("win:d=8,o=5,b=200:c,e,g,c6")
            self.hs_check(3, self.mm_guesses.size())
        elif self.mm_guesses.size() >= 8
            self.mm_state = 2
            self.play_tone("lose:d=4,o=4,b=160:g,c")
        else
            self.play_tone("step:d=16,o=5,b=240:g")
        end
    end

    def mm_input(act)
        if self.mm_state != 0
            if act == "A" || act == "B" || act == "BTN_MID" self.mm_init() end
            return
        end
        if act == "UP" self.mm_slot = (self.mm_slot + 3) % 4
        elif act == "DOWN" self.mm_slot = (self.mm_slot + 1) % 4
        elif act == "RIGHT" || act == "BTN_RIGHT" self.mm_cur[self.mm_slot] = (self.mm_cur[self.mm_slot] + 1) % 6
        elif act == "LEFT" || act == "BTN_LEFT" self.mm_cur[self.mm_slot] = (self.mm_cur[self.mm_slot] + 5) % 6
        elif act == "A" self.mm_submit()
        elif act == "BTN_MID"
            if self.mm_slot < 3 self.mm_slot += 1
            else self.mm_slot = 0 self.mm_submit() end
        end
    end

    def mm_draw()
        rect_fill(17, 0, 1, 16, 0x262B38)
        var blink = ((self.tick / 12) % 2) == 0
        for r : 0..3
            var y = 2 + r * 3
            var c = self.mm_colors[self.mm_cur[r]]
            rect_fill(4, y, 2, 2, c)
            if self.mm_state == 0 && r == self.mm_slot && blink
                rect_fill(2, y, 1, 2, 0xFFFFFF)
                rect_fill(7, y, 1, 2, 0xFFFFFF)
            end
        end
        if self.mm_state == 1
            text(9, 10, "OK", 0x4ADE80)
        elif self.mm_state == 2
            for r : 0..3 rect_fill(12, 2 + r * 3, 2, 2, self.mm_colors[self.mm_secret[r]]) end
            text(9, 10, "X", 0xEF4444)
        else
            text(10, 10, str(8 - self.mm_guesses.size()), 0x94A3B8)
        end

        for i : 0..7
            var gx = 19 + i * 4
            if i < self.mm_guesses.size()
                var entry = self.mm_guesses[i]
                var g = entry[0]
                var ex = entry[1]
                var pa = entry[2]
                for r : 0..3
                    var y = 2 + r * 3
                    rect_fill(gx, y, 2, 2, self.mm_colors[g[r]])
                    var fb = 0x1A1F2E
                    if r < ex fb = 0xFFFFFF
                    elif r < ex + pa fb = 0xF97316
                    end
                    rect_fill(gx + 2, y, 1, 2, fb)
                end
                rect_fill(gx, 14, 3, 1, 0x334155)
            else
                for r : 0..3 rect_fill(gx, 2 + r * 3, 2, 2, 0x1A1F2E) end
                if i == self.mm_guesses.size() && self.mm_state == 0
                    rect_fill(gx, 14, 2, 1, 0x38BDF8)
                end
            end
        end
    end

    # =========================================================================
    # Game 4: Binary Lockpick (52x16)
    # =========================================================================
    def lp_init()
        self.lp_target = 1 + self.rand_int(254)
        var v = self.lp_target
        var steps = 4 + self.rand_int(3)
        for i : 0..steps - 1
            var op = self.rand_int(4)
            if op == 0 v = ((v << 1) | (v >> 7)) & 0xFF
            elif op == 1 v = ((v >> 1) | ((v & 1) << 7)) & 0xFF
            elif op == 2 v = v ^ 0x55
            else v = v ^ 0x01
            end
        end
        if v == self.lp_target v = v ^ 0x01 end
        self.lp_cur = v
        self.lp_moves = 0
        self.lp_won = false
    end

    def lp_input(act)
        if self.lp_won
            if act == "A" || act == "B" || act == "BTN_MID" self.lp_init() end
            return
        end
        if act == "B" self.lp_init() return end

        if act == "LEFT" || act == "BTN_LEFT"
            self.lp_cur = ((self.lp_cur << 1) | (self.lp_cur >> 7)) & 0xFF
        elif act == "RIGHT"
            self.lp_cur = ((self.lp_cur >> 1) | ((self.lp_cur & 1) << 7)) & 0xFF
        elif act == "UP"
            self.lp_cur = (self.lp_cur ^ 0x55) & 0xFF
        elif act == "DOWN" || act == "BTN_MID"
            self.lp_cur = (~self.lp_cur) & 0xFF
        elif act == "A" || act == "BTN_RIGHT"
            self.lp_cur = (self.lp_cur ^ 0x01) & 0xFF
        else
            return
        end
        self.lp_moves += 1
        if self.lp_cur == self.lp_target
            self.lp_won = true
            self.play_tone("open:d=8,o=5,b=220:e,g,b,e6")
            self.hs_check(4, self.lp_moves)
        end
    end

    def lp_draw()
        var matches = 0
        for b : 0..7
            var bit = 7 - b
            var x = b * 4
            var t_on = (self.lp_target >> bit) & 1
            var c_on = (self.lp_cur >> bit) & 1
            if t_on == c_on matches += 1 end
            var t_col = t_on == 1 ? 0xFACC15 : 0x1E293B
            var c_col = self.lp_won ? (c_on == 1 ? 0x22C55E : 0x1E293B) : (c_on == 1 ? 0x38BDF8 : 0x1E293B)
            rect_fill(x, 1, 3, 4, t_col)
            rect_fill(x, 7, 3, 4, c_col)
            rect_fill(x, 13, 3, 2, t_on == c_on ? 0x22C55E : 0xEF4444)
        end
        rect_fill(32, 0, 1, 16, 0x262B38)
        var mv = self.lp_moves < 10 ? ("0" + str(self.lp_moves)) : str(self.lp_moves)
        text(34, 6, mv, self.lp_won ? 0x22C55E : 0xF8FAFC)

        # Padlock icon (7x7 at x=44..50, y=1..7)
        var lcol = self.lp_won ? 0x22C55E : 0xF59E0B
        if self.lp_won
            rect_fill(46, 0, 3, 1, lcol)
            rect_fill(49, 1, 1, 2, lcol)
        else
            rect_fill(45, 1, 5, 1, lcol)
            pixel(45, 2, lcol) pixel(49, 2, lcol)
            pixel(45, 3, lcol) pixel(49, 3, lcol)
        end
        rect_fill(44, 4, 7, 4, lcol)
        rect_fill(47, 5, 1, 2, 0x000000)

        # 8-segment match bar (y=11..14, x=35..50)
        for i : 0..7
            var col = i < matches ? 0x22C55E : 0x1E293B
            rect_fill(35 + i * 2, 11, 1, 4, col)
        end
    end

    # =========================================================================
    # Main Loop (52x16)
    # =========================================================================
    def draw()
        self.tick += 1
        if (now_ms() - self.last_input_at) >= 120000
            self.mode = -1
            self.last_input_at = now_ms()
            self.rot_paused = false
            try
                rotation.resume()
                rotation.next()
            except ..
            end
            return
        end
        if self.mode != -1 && self.btn_m_at > 0 && (now_ms() - self.btn_m_at) >= 1200
            self.btn_m_at = 0
        self.last_input_at = now_ms()
        self.rot_paused = false
        self.is_active = false
        self.exit_confirm = false
            self.on_action("MENU")
        end
        clear()
        if self.exit_confirm != 0 && self.exit_confirm != false
            text(11, 6, self.exit_confirm == 2 ? "MENU?" : "EXIT?", 0xFACC15)
            text(6, 13, "A:YES B:NO", 0xFFFFFF)
        elif self.hs_active
            self.hs_draw()
        elif self.mode == -1
            var names = ["SIMON", "TETRIS", "SNAKE", "MASTER", "LOCK"]
            var cols = [0x22C55E, 0x06B6D4, 0xEF4444, 0xD946EF, 0xFACC15]
            rect_fill(3, 1, 6, 6, cols[self.menu_idx])
            text(12, 6, names[self.menu_idx], 0xFFFFFF)
            var hs = self.hs_list[self.menu_idx]
            var hs_str = hs["score"] > 0 ? ("HI " + hs["name"] + " " + str(hs["score"])) : "HI ---"
            text(12, 12, hs_str, 0xFACC15)
            for i : 0..4
                var c = (i == self.menu_idx) ? cols[i] : 0x334155
                rect_fill(12 + i * 7, 14, 5, 2, c)
            end
        elif self.mode == 0
            self.simon_update()
            self.simon_draw()
        elif self.mode == 1
            self.tet_update()
            self.tet_draw()
        elif self.mode == 2
            self.snk_update()
            self.snk_draw()
        elif self.mode == 3
            self.mm_draw()
        elif self.mode == 4
            self.lp_draw()
        end
    end
end

return AwtrixArcade()
