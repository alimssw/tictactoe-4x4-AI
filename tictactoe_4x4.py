#!/usr/bin/env python3
# Tic-Tac-Toe

import pygame
import sys
import time
from dataclasses import dataclass
from typing import List, Optional, Tuple
import random

# ====== GAME CONSTANTS ======
EMPTY = " "
X = "X"  # First player
O = "O"  # Second player

# FIXED: Balanced depths
DIFFICULTY_DEPTH = {
    "Easy": 1,      # Very easy
    "Medium": 2,    # Winnable with strategy
    "Hard": 5       # Strong, near-perfect
}

# ====== UI CONSTANTS ======
WIDTH, HEIGHT = 1100, 820
MARGIN_TOP = 160
LEFT_BAR_W = 220
RIGHT_BAR_W = 220

# Neon theme
BG_TOP = (5, 5, 5)
BG_BOTTOM = (8, 18, 8)
SIDE_TOP = (10, 10, 10)
SIDE_BOTTOM = (15, 45, 15)
PANEL_TOP = (8, 8, 8)
PANEL_BOTTOM = (12, 24, 12)

GRID_LINE = (42, 255, 102)
GRID_FRAME = (42, 255, 102)
WHITE = (235, 245, 238)
TEXT_DIM = (190, 210, 195)
ACCENT = (42, 255, 102)
ACCENT_2 = (255, 205, 130)
WIN_HL = (80, 255, 150)
X_COLOR = (42, 255, 130)
O_COLOR = (255, 120, 120)
HINT_COLOR = (255, 255, 100)

BUTTON_IDLE = (20, 24, 22)
BUTTON_ACTIVE = GRID_LINE
BUTTON_HOVER = (30, 180, 80)
BUTTON_BORDER = (60, 120, 70)
OVERLAY_BG = (0, 0, 0, 170)

ANIM_MS = 220
SHOCK_DURATION = 450

pygame.init()
pygame.display.set_caption("Tic-Tac-Toe — Neon AI Edition")
screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
clock = pygame.time.Clock()
pygame.mouse.set_visible(False)

# ====== FONTS ======
def load_font(size, bold=False):
    return pygame.font.SysFont("segoeui", size, bold=bold)

FONT_MEGA = load_font(72, True)
FONT_H1 = load_font(32, True)
FONT_H2 = load_font(22, True)
FONT_H3 = load_font(18, True)
FONT_BTN = load_font(17, True)
FONT_SMALL = load_font(14, False)
FONT_TINY = load_font(12, False)

@dataclass
class Button:
    rect: pygame.Rect
    label: str
    on_click: callable
    active: bool = False
    hovered: bool = False

    def draw(self, surf):
        if self.active:
            bg = BUTTON_ACTIVE
            txt_col = (10, 20, 12)
        elif self.hovered:
            bg = BUTTON_HOVER
            txt_col = WHITE
        else:
            bg = BUTTON_IDLE
            txt_col = WHITE
        
        pygame.draw.rect(surf, bg, self.rect, border_radius=10)
        pygame.draw.rect(surf, BUTTON_BORDER, self.rect, 2, border_radius=10)
        txt = FONT_BTN.render(self.label, True, txt_col)
        surf.blit(txt, txt.get_rect(center=self.rect.center))

    def handle(self, pos):
        if self.rect.collidepoint(pos):
            if self.on_click:
                self.on_click()
            return True
        return False
    
    def update_hover(self, pos):
        self.hovered = self.rect.collidepoint(pos)

@dataclass
class MoveStats:
    expanded_nodes: int = 0
    pruned_branches: int = 0
    duration_ms: float = 0.0
    depth_used: int = 0

class Board:
    def __init__(self, size):
        self.size = size
        self.grid = [[EMPTY for _ in range(size)] for _ in range(size)]

    def clone(self):
        b = Board(self.size)
        b.grid = [row[:] for row in self.grid]
        return b

    def available_moves(self):
        return [(r, c) for r in range(self.size) for c in range(self.size) if self.grid[r][c] == EMPTY]

    def place(self, r, c, p):
        self.grid[r][c] = p

    def winner(self):
        # Check rows and columns
        for i in range(self.size):
            if all(self.grid[i][j] == X for j in range(self.size)):
                return X
            if all(self.grid[i][j] == O for j in range(self.size)):
                return O
            if all(self.grid[j][i] == X for j in range(self.size)):
                return X
            if all(self.grid[j][i] == O for j in range(self.size)):
                return O
        
        # Check diagonals
        if all(self.grid[i][i] == X for i in range(self.size)):
            return X
        if all(self.grid[i][i] == O for i in range(self.size)):
            return O
        if all(self.grid[i][self.size-1-i] == X for i in range(self.size)):
            return X
        if all(self.grid[i][self.size-1-i] == O for i in range(self.size)):
            return O
        
        return None

    def is_full(self):
        return all(self.grid[r][c] != EMPTY for r in range(self.size) for c in range(self.size))

    def terminal(self):
        return self.winner() or self.is_full()

    def evaluate(self):
        w = self.winner()
        if w == X:
            return 10000
        if w == O:
            return -10000
        if self.is_full():
            return 0

        score = 0
        lines = []
        for i in range(self.size):
            lines.append([(i, j) for j in range(self.size)])
            lines.append([(j, i) for j in range(self.size)])
        lines.append([(i, i) for i in range(self.size)])
        lines.append([(i, self.size-1-i) for i in range(self.size)])

        for line in lines:
            x_count = sum(1 for r, c in line if self.grid[r][c] == X)
            o_count = sum(1 for r, c in line if self.grid[r][c] == O)
            
            if o_count == 0 and x_count > 0:
                score += x_count ** 2
            if x_count == 0 and o_count > 0:
                score -= o_count ** 2

        center = self.size // 2
        if self.grid[center][center] == X:
            score += 10
        elif self.grid[center][center] == O:
            score -= 10

        return score

    def get_win_line(self):
        for i in range(self.size):
            if all(self.grid[i][j] != EMPTY and self.grid[i][j] == self.grid[i][0] for j in range(self.size)):
                return [(i, j) for j in range(self.size)]
            if all(self.grid[j][i] != EMPTY and self.grid[j][i] == self.grid[0][i] for j in range(self.size)):
                return [(j, i) for j in range(self.size)]
        
        if all(self.grid[i][i] != EMPTY and self.grid[i][i] == self.grid[0][0] for i in range(self.size)):
            return [(i, i) for i in range(self.size)]
        if all(self.grid[i][self.size-1-i] != EMPTY and self.grid[i][self.size-1-i] == self.grid[0][self.size-1] for i in range(self.size)):
            return [(i, self.size-1-i) for i in range(self.size)]
        
        return None

def minimax(board, depth, maximizing, alpha, beta, ab, stats):
    stats.depth_used = max(stats.depth_used, depth)
    w = board.winner()
    if w == X:
        return 10000, None
    if w == O:
        return -10000, None
    if depth == 0 or board.is_full():
        return board.evaluate(), None

    best_move = None

    if maximizing:
        value = -10**9
        for r, c in board.available_moves():
            stats.expanded_nodes += 1
            b2 = board.clone()
            b2.place(r, c, X)
            score, _ = minimax(b2, depth - 1, False, alpha, beta, ab, stats)
            if score > value:
                value, best_move = score, (r, c)
            if ab:
                alpha = max(alpha, value)
                if beta <= alpha:
                    stats.pruned_branches += 1
                    break
        return value, best_move
    else:
        value = 10**9
        for r, c in board.available_moves():
            stats.expanded_nodes += 1
            b2 = board.clone()
            b2.place(r, c, O)
            score, _ = minimax(b2, depth - 1, True, alpha, beta, ab, stats)
            if score < value:
                value, best_move = score, (r, c)
            if ab:
                beta = min(beta, value)
                if beta <= alpha:
                    stats.pruned_branches += 1
                    break
        return value, best_move

def draw_vertical_gradient(surf, rect, top_color, bottom_color):
    x, y, w, h = rect
    for i in range(h):
        t = i / max(1, h - 1)
        r = int(top_color[0] + t * (bottom_color[0] - top_color[0]))
        g = int(top_color[1] + t * (bottom_color[1] - top_color[1]))
        b = int(top_color[2] + t * (bottom_color[2] - top_color[2]))
        pygame.draw.line(surf, (r, g, b), (x, y + i), (x + w, y + i))

def rounded_rect(surf, color, rect, radius, width=0):
    pygame.draw.rect(surf, color, rect, width, border_radius=radius)

def draw_glow(surf, center, size, color):
    glow = pygame.Surface((size * 2, size), pygame.SRCALPHA)
    pygame.draw.ellipse(glow, (*color, 110), glow.get_rect())
    surf.blit(glow, glow.get_rect(center=center))

def draw_cursor(surf, pos):
    x, y = pos
    size, gap, col = 12, 4, GRID_LINE
    pygame.draw.line(surf, col, (x - size, y), (x - gap, y), 2)
    pygame.draw.line(surf, col, (x + gap, y), (x + size, y), 2)
    pygame.draw.line(surf, col, (x, y - size), (x, y - gap), 2)
    pygame.draw.line(surf, col, (x, y + gap), (x, y + size), 2)
    pygame.draw.circle(surf, col, (x, y), 2)

class MainMenu:
    def __init__(self):
        self.grid_size = 4
        self.game_mode = "PvE"
        self.first_player = "Human"
        self.ai_difficulty = "Medium"
        self.ai1_difficulty = "Medium"
        self.ai2_difficulty = "Hard"
        self.use_alpha_beta = True
        
        # Animated particles
        self.particles = []
        for _ in range(40):
            self.particles.append({
                'x': random.randint(0, WIDTH),
                'y': random.randint(0, HEIGHT),
                'vx': random.uniform(-0.3, 0.3),
                'vy': random.uniform(-0.3, 0.3),
                'size': random.randint(1, 2)
            })
        
        self.create_buttons()
    
    def create_buttons(self):
        y = 200
        x_center = WIDTH // 2
        
        # Grid size buttons
        self.grid_buttons = []
        for i, size in enumerate([3, 4]):
            btn = Button(pygame.Rect(x_center - 115 + i * 120, y, 100, 45), 
                        f"{size}x{size}", lambda s=size: self.set_grid_size(s))
            btn.active = (size == self.grid_size)
            self.grid_buttons.append(btn)
        
        y += 100
        
        # Mode buttons
        self.mode_buttons = []
        for i, mode in enumerate(["PvP", "PvE", "EvE"]):
            btn = Button(pygame.Rect(x_center - 175 + i * 120, y, 100, 45),
                        mode, lambda m=mode: self.set_mode(m))
            btn.active = (mode == self.game_mode)
            self.mode_buttons.append(btn)
        
        y += 100
        
        # First player (PvE)
        self.first_buttons = []
        for i, who in enumerate(["Human", "AI"]):
            btn = Button(pygame.Rect(x_center - 115 + i * 120, y, 100, 45),
                        who, lambda w=who: self.set_first(w))
            btn.active = (who == self.first_player)
            self.first_buttons.append(btn)
        
        y += 100
        
        # Difficulty (PvE)
        self.diff_buttons = []
        for i, diff in enumerate(["Easy", "Medium", "Hard"]):
            btn = Button(pygame.Rect(x_center - 175 + i * 120, y, 100, 45),
                        diff, lambda d=diff: self.set_difficulty(d))
            btn.active = (diff == self.ai_difficulty)
            self.diff_buttons.append(btn)
        
        y += -100
        
        # AI1 difficulty (EvE)
        self.ai1_buttons = []
        for i, diff in enumerate(["Easy", "Medium", "Hard"]):
            btn = Button(pygame.Rect(x_center - 175 + i * 120, y, 100, 45),
                        diff, lambda d=diff: self.set_ai1(d))
            btn.active = (diff == self.ai1_difficulty)
            self.ai1_buttons.append(btn)
        
        y += 100
        
        # AI2 difficulty (EvE)
        self.ai2_buttons = []
        for i, diff in enumerate(["Easy", "Medium", "Hard"]):
            btn = Button(pygame.Rect(x_center - 175 + i * 120, y, 100, 45),
                        diff, lambda d=diff: self.set_ai2(d))
            btn.active = (diff == self.ai2_difficulty)
            self.ai2_buttons.append(btn)
        
        y += 100
        
        # Alpha-Beta
        self.ab_buttons = []
        for i, (name, val) in enumerate([("Minimax", False), ("Alpha-Beta", True)]):
            btn = Button(pygame.Rect(x_center - 115 + i * 120, y, 100, 45),
                        name, lambda v=val: self.set_ab(v))
            btn.active = (val == self.use_alpha_beta)
            self.ab_buttons.append(btn)
        
        # Start button
        self.start_button = Button(pygame.Rect(x_center - 120, HEIGHT - 110, 240, 65),
                                   "START GAME", None)
    
    def set_grid_size(self, size):
        self.grid_size = size
        for btn in self.grid_buttons:
            btn.active = (btn.label == f"{size}x{size}")
    
    def set_mode(self, mode):
        self.game_mode = mode
        for btn in self.mode_buttons:
            btn.active = (btn.label == mode)
    
    def set_first(self, who):
        self.first_player = who
        for btn in self.first_buttons:
            btn.active = (btn.label == who)
    
    def set_difficulty(self, diff):
        self.ai_difficulty = diff
        for btn in self.diff_buttons:
            btn.active = (btn.label == diff)
    
    def set_ai1(self, diff):
        self.ai1_difficulty = diff
        for btn in self.ai1_buttons:
            btn.active = (btn.label == diff)
    
    def set_ai2(self, diff):
        self.ai2_difficulty = diff
        for btn in self.ai2_buttons:
            btn.active = (btn.label == diff)
    
    def set_ab(self, val):
        self.use_alpha_beta = val
        for btn in self.ab_buttons:
            btn.active = (btn.label == "Alpha-Beta") == val
    
    def update(self, mouse_pos):
        for btn in self.grid_buttons + self.mode_buttons + self.ab_buttons:
            btn.update_hover(mouse_pos)
        
        if self.game_mode == "PvE":
            for btn in self.first_buttons + self.diff_buttons:
                btn.update_hover(mouse_pos)
        elif self.game_mode == "EvE":
            for btn in self.ai1_buttons + self.ai2_buttons:
                btn.update_hover(mouse_pos)
        
        self.start_button.update_hover(mouse_pos)
        
        # Update particles
        for p in self.particles:
            p['x'] += p['vx']
            p['y'] += p['vy']
            if p['x'] < 0 or p['x'] > WIDTH:
                p['vx'] *= -1
            if p['y'] < 0 or p['y'] > HEIGHT:
                p['vy'] *= -1
    
    def handle_click(self, pos):
        for btn in self.grid_buttons + self.mode_buttons + self.ab_buttons:
            if btn.handle(pos):
                return None
        
        if self.game_mode == "PvE":
            for btn in self.first_buttons + self.diff_buttons:
                if btn.handle(pos):
                    return None
        elif self.game_mode == "EvE":
            for btn in self.ai1_buttons + self.ai2_buttons:
                if btn.handle(pos):
                    return None
        
        if self.start_button.handle(pos):
            return "start"
        
        return None
    
    def draw(self, surface):
        surface.fill(BG_TOP)
        draw_vertical_gradient(surface, (0, 0, WIDTH, HEIGHT), BG_TOP, BG_BOTTOM)
        
        # Particles
        for p in self.particles:
            s = pygame.Surface((p['size']*2, p['size']*2), pygame.SRCALPHA)
            pygame.draw.circle(s, (*GRID_LINE, 80), (p['size'], p['size']), p['size'])
            surface.blit(s, (int(p['x']), int(p['y'])))
        
        # Title with glow
        for dx, dy in [(-3, -3), (3, -3), (-3, 3), (3, 3)]:
            glow = FONT_MEGA.render("TIC-TAC-TOE", True, (20, 120, 50))
            surface.blit(glow, glow.get_rect(center=(WIDTH // 2 + dx, 100 + dy)))
        
        title = FONT_MEGA.render("TIC-TAC-TOE", True, GRID_LINE)
        surface.blit(title, title.get_rect(center=(WIDTH // 2, 100)))
        
        # Labels with bigger font - positioned ABOVE buttons
        label_positions = {
            "GRID SIZE": 175,
            "GAME MODE": 275,
            "FIRST PLAYER": 375,
            "AI DIFFICULTY": 475,
            "AI 1 (X)": 375,
            "AI 2 (O)": 475,
            "ALGORITHM": 575
        }
        
        labels_to_show = ["GRID SIZE", "GAME MODE"]
        
        if self.game_mode == "PvE":
            labels_to_show.extend(["FIRST PLAYER", "AI DIFFICULTY"])
        elif self.game_mode == "EvE":
            labels_to_show.extend(["AI 1 (X)", "AI 2 (O)"])
        
        labels_to_show.append("ALGORITHM")
        
        for label in labels_to_show:
            if label in label_positions:
                txt = FONT_H3.render(label, True, ACCENT)
                surface.blit(txt, txt.get_rect(center=(WIDTH // 2, label_positions[label])))
        
        # Draw buttons
        for btn in self.grid_buttons + self.mode_buttons + self.ab_buttons:
            btn.draw(surface)
        
        if self.game_mode == "PvE":
            for btn in self.first_buttons + self.diff_buttons:
                btn.draw(surface)
        elif self.game_mode == "EvE":
            for btn in self.ai1_buttons + self.ai2_buttons:
                btn.draw(surface)
        
        # Start button with glow
        draw_glow(surface, self.start_button.rect.center, 120, GRID_LINE)
        self.start_button.draw(surface)

# [CONTINUING WITH GAME CLASS - keeping original perfect interface]

class GameApp:
    def __init__(self, config):
        self.grid_size = config.grid_size
        self.game_mode = config.game_mode
        self.first_player = config.first_player
        self.ai_difficulty = config.ai_difficulty
        self.ai1_difficulty = config.ai1_difficulty
        self.ai2_difficulty = config.ai2_difficulty
        self.alpha_beta = config.use_alpha_beta
        
        self.board = Board(self.grid_size)
        self.current_player = X  # First player is always X
        self.game_started = True
        self.message = ""
        self.last_stats = None
        self.win_line = None
        self.end_modal = None
        self.placed_anims = []
        self.hover_cell = None
        self.hint_move = None
        self.show_hint = False
        
        # EvE mode control
        self.ai_paused = False  # For EvE mode manual stepping
        self.next_move_ready = None  # Store calculated move
        
        # Stats
        self.total_moves = 0
        self.x_wins = 0
        self.o_wins = 0
        self.draws = 0
        self.ai_times = []
        
        # Effects
        self.effects = []
        
        # UI
        self.buttons = []
        self.make_buttons()
        
        # Set initial message
        if self.game_mode == "PvP":
            self.message = "Player 1 (X)'s turn"
        elif self.game_mode == "PvE":
            if self.first_player == "Human":
                self.message = "Your turn (X)"
            else:
                self.message = "AI thinking (X)..."
                self.schedule_ai_move()
        else:  # EvE
            self.message = "AI 1 (X) - Click 'Next Move' to start"
            self.schedule_ai_move()  # Prepare first move
    
    def make_buttons(self):
        def get_hint():
            if self.game_mode == "PvE" and not self.end_modal:
                is_human_turn = (self.current_player == X and self.first_player == "Human") or \
                               (self.current_player == O and self.first_player == "AI")
                if is_human_turn and not self.hint_move:
                    self.calculate_hint()
        
        def next_move():
            if self.game_mode == "EvE" and not self.end_modal and self.next_move_ready:
                self.execute_ai_move()
        
        self.buttons.append(Button(pygame.Rect(0, 0, 160, 42), "Get Hint", get_hint))
        self.buttons.append(Button(pygame.Rect(0, 0, 160, 42), "Next Move", next_move))
    
    def calculate_hint(self):
        """Calculate hint using depth 4 for very strong suggestions"""
        stats = MoveStats()
        maximizing = (self.current_player == X)
        _, move = minimax(self.board, 4, maximizing, -10**9, 10**9, self.alpha_beta, stats)
        if move:
            self.hint_move = move
            self.show_hint = True
    
    def schedule_ai_move(self):
        """Calculate AI move - for EvE, prepare it; for PvE, execute immediately"""
        if self.end_modal:
            return
        
        difficulty = self.get_current_difficulty()
        depth = DIFFICULTY_DEPTH[difficulty]
        
        # Add randomness for Easy/Medium
        if difficulty == "Easy" and random.random() < 0.5:
            moves = self.board.available_moves()
            if moves:
                move = random.choice(moves)
                if self.game_mode == "EvE":
                    self.next_move_ready = move
                    return
                else:
                    self.make_ai_move(move)
            return
        elif difficulty == "Medium" and random.random() < 0.3:  # Increased to 30% for easier
            moves = self.board.available_moves()
            if moves and len(moves) > 3:
                subset = random.sample(moves, min(len(moves), max(3, len(moves) // 2)))
                move = random.choice(subset)
                if self.game_mode == "EvE":
                    self.next_move_ready = move
                    return
                else:
                    self.make_ai_move(move)
                    return
        
        # Use minimax
        stats = MoveStats()
        t0 = time.time()
        maximizing = (self.current_player == X)
        _, move = minimax(self.board, depth, maximizing, -10**9, 10**9, self.alpha_beta, stats)
        stats.duration_ms = (time.time() - t0) * 1000
        
        self.last_stats = stats
        self.ai_times.append(stats.duration_ms)
        
        if move:
            if self.game_mode == "EvE":
                self.next_move_ready = move
            else:
                self.make_ai_move(move)
    
    def execute_ai_move(self):
        """Execute the prepared AI move (for EvE mode)"""
        if self.next_move_ready:
            self.make_ai_move(self.next_move_ready)
            self.next_move_ready = None
            
            # Prepare next move if game continues
            if not self.end_modal and self.game_mode == "EvE":
                self.schedule_ai_move()
    
    def make_ai_move(self, move):
        r, c = move
        self.board.place(r, c, self.current_player)
        self.placed_anims.append((r, c, self.current_player, pygame.time.get_ticks()))
        self.add_shockwave(r, c)
        self.total_moves += 1
        
        winner = self.board.winner()
        if winner:
            self.end_round(winner)
            return
        
        if self.board.is_full():
            self.draws += 1
            self.end_round(None)
            return
        
        # Switch player
        self.current_player = O if self.current_player == X else X
        
        if self.game_mode == "EvE":
            self.message = f"AI {'1' if self.current_player == X else '2'} ({self.current_player}) - Click 'Next Move'"
            # Don't auto-schedule, wait for button click
        elif self.game_mode == "PvE":
            is_human_turn = (self.current_player == X and self.first_player == "Human") or \
                           (self.current_player == O and self.first_player == "AI")
            if is_human_turn:
                self.message = f"Your turn ({self.current_player})"
            else:
                self.message = f"AI thinking ({self.current_player})..."
                pygame.display.flip()
                self.schedule_ai_move()
    
    def get_current_difficulty(self):
        if self.game_mode == "PvE":
            return self.ai_difficulty
        elif self.game_mode == "EvE":
            return self.ai1_difficulty if self.current_player == X else self.ai2_difficulty
        return "Medium"
    
    @property
    def grid_origin(self):
        grid_size = 520
        center_width = screen.get_width() - LEFT_BAR_W - RIGHT_BAR_W
        x = LEFT_BAR_W + (center_width - grid_size) // 2
        y = MARGIN_TOP + 20
        return x, y, grid_size
    
    @property
    def cell_size(self):
        return 520 // self.grid_size
    
    def draw_top(self):
        draw_vertical_gradient(screen, (0, 0, screen.get_width(), MARGIN_TOP), PANEL_TOP, PANEL_BOTTOM)
        
        title = f"{self.grid_size}x{self.grid_size} Tic-Tac-Toe — Neon AI Edition"
        t1 = FONT_H1.render(title, True, WHITE)
        screen.blit(t1, (LEFT_BAR_W + 20, 16))
        
        mode_info = f"Mode: {self.game_mode}"
        if self.game_mode == "PvE":
            mode_info += f" | AI: {self.ai_difficulty}"
        elif self.game_mode == "EvE":
            mode_info += f" | AI1: {self.ai1_difficulty} vs AI2: {self.ai2_difficulty}"
        mode_info += f" | AB: {'On' if self.alpha_beta else 'Off'}"
        
        t2 = FONT_H3.render(mode_info, True, TEXT_DIM)
        screen.blit(t2, (LEFT_BAR_W + 20, 52))
        
        msg = FONT_H2.render(self.message, True, ACCENT_2 if "win" in self.message.lower() else WHITE)
        screen.blit(msg, (LEFT_BAR_W + 20, 98))
        
        if self.last_stats:
            s = self.last_stats
            st = FONT_SMALL.render(
                f"Nodes: {s.expanded_nodes} | Pruned: {s.pruned_branches} | Depth: {s.depth_used} | Time: {s.duration_ms:.1f} ms",
                True, TEXT_DIM)
            screen.blit(st, (LEFT_BAR_W + 20, 130))
    
    def draw_left_panel(self):
        rect = pygame.Rect(0, MARGIN_TOP, LEFT_BAR_W, screen.get_height() - MARGIN_TOP)
        draw_vertical_gradient(screen, rect, SIDE_TOP, SIDE_BOTTOM)
        
        card = pygame.Rect(14, MARGIN_TOP + 18, LEFT_BAR_W - 28, 260)
        rounded_rect(screen, (14, 22, 14), card, 14)
        pygame.draw.rect(screen, GRID_FRAME, card, 2, border_radius=14)
        
        y = card.top + 16
        for i, txt in enumerate(["Université", "Saint-Joseph", "de Beyrouth"]):
            col = ACCENT if i == 0 else WHITE
            img = FONT_H3.render(txt, True, col)
            screen.blit(img, (card.left + 12, y))
            y += 24
        
        screen.blit(FONT_SMALL.render("Artificial Intelligence (AI)", True, TEXT_DIM), (card.left + 12, y))
        y += 20
        screen.blit(FONT_SMALL.render("Instructor:", True, TEXT_DIM), (card.left + 12, y))
        y += 18
        screen.blit(FONT_SMALL.render("Dr. Chantal Saad Hajjar", True, WHITE), (card.left + 12, y))
        y += 24
        screen.blit(FONT_SMALL.render("Students:", True, TEXT_DIM), (card.left + 12, y))
        y += 20
        
        for name in ["• Ali Moussawi", "• Rayan Salman", "• Yves Chalhoub"]:
            screen.blit(FONT_TINY.render(name, True, WHITE), (card.left + 22, y))
            y += 18
        
        y += 16
        
        # Stats box
        stats_box = pygame.Rect(card.left, y, card.w, 220)
        rounded_rect(screen, (10, 18, 10), stats_box, 12)
        pygame.draw.rect(screen, GRID_FRAME, stats_box, 2, border_radius=12)
        
        yy = stats_box.top + 12
        title = FONT_SMALL.render("GAME STATS", True, ACCENT)
        screen.blit(title, (stats_box.left + 12, yy))
        yy += 26
        
        ms = f"{self.last_stats.duration_ms:.1f} ms" if self.last_stats else "--"
        nd = str(self.last_stats.expanded_nodes) if self.last_stats else "--"
        pr = str(self.last_stats.pruned_branches) if self.last_stats else "--"
        dp = str(self.last_stats.depth_used) if self.last_stats else "--"
        avg_ms = f"{(sum(self.ai_times)/len(self.ai_times)):.1f} ms" if self.ai_times else "--"
        
        lines = [
            f"• Last Move Time: {ms}",
            f"• Nodes Explored: {nd}",
            f"• Branches Pruned: {pr}",
            f"• Depth Reached: {dp}",
            f"• Total Moves: {self.total_moves}",
            f"• X Wins: {self.x_wins}",
            f"• O Wins: {self.o_wins}",
            f"• Draws: {self.draws}",
            f"• AI Avg Time: {avg_ms}",
        ]
        
        for line in lines:
            txt = FONT_TINY.render(line, True, WHITE)
            screen.blit(txt, (stats_box.left + 12, yy))
            yy += 18
    
    def draw_right_panel(self):
        rect = pygame.Rect(screen.get_width() - RIGHT_BAR_W, MARGIN_TOP, RIGHT_BAR_W, screen.get_height() - MARGIN_TOP)
        draw_vertical_gradient(screen, rect, SIDE_TOP, SIDE_BOTTOM)
        
        pad = 14
        x = rect.left + pad
        
        # Buttons based on mode
        if self.game_mode == "PvE":
            # Hint button
            btn = self.buttons[0]
            btn.rect = pygame.Rect(x, rect.bottom - 70, RIGHT_BAR_W - 2 * pad, 42)
            btn.draw(screen)
        elif self.game_mode == "EvE":
            # Next Move button
            btn = self.buttons[1]
            btn.rect = pygame.Rect(x, rect.bottom - 70, RIGHT_BAR_W - 2 * pad, 42)
            btn.draw(screen)
    
    def draw_grid(self):
        start_x, start_y, grid_size = self.grid_origin
        cell_size = self.cell_size
        cx, cy = start_x + grid_size // 2, start_y + grid_size // 2
        
        draw_glow(screen, (cx, cy), grid_size // 2 + 50, GRID_FRAME)
        
        frame = pygame.Rect(start_x - 10, start_y - 10, grid_size + 20, grid_size + 20)
        rounded_rect(screen, (10, 18, 10), frame, 16)
        pygame.draw.rect(screen, GRID_FRAME, frame, 3, border_radius=16)
        
        # Draw cells
        for r in range(self.grid_size):
            for c in range(self.grid_size):
                rect = pygame.Rect(start_x + c * cell_size + 4, start_y + r * cell_size + 4, cell_size - 8, cell_size - 8)
                rounded_rect(screen, (12, 16, 14), rect, 10)
        
        # Grid lines
        for i in range(1, self.grid_size):
            y = start_y + i * cell_size
            pygame.draw.line(screen, GRID_LINE, (start_x + 6, y), (start_x + grid_size - 6, y), 4)
        for i in range(1, self.grid_size):
            x = start_x + i * cell_size
            pygame.draw.line(screen, GRID_LINE, (x, start_y + 6), (x, start_y + grid_size - 6), 4)
        
        # Win line
        if self.win_line:
            for r, c in self.win_line:
                rect = pygame.Rect(start_x + c * cell_size + 4, start_y + r * cell_size + 4, cell_size - 8, cell_size - 8)
                rounded_rect(screen, WIN_HL, rect, 10)
        
        # Hint
        if self.show_hint and self.hint_move:
            r, c = self.hint_move
            if self.board.grid[r][c] == EMPTY:
                rect = pygame.Rect(start_x + c * cell_size + 4, start_y + r * cell_size + 4, cell_size - 8, cell_size - 8)
                pulse = (pygame.time.get_ticks() % 1000) / 1000.0
                alpha = int(100 + 100 * abs(pulse - 0.5) * 2)
                s = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
                pygame.draw.rect(s, (*HINT_COLOR, alpha), s.get_rect(), border_radius=10)
                pygame.draw.rect(s, HINT_COLOR, s.get_rect(), 3, border_radius=10)
                screen.blit(s, rect.topleft)
        
        # Draw X and O
        font_size = min(64, cell_size - 20)
        font_cell = load_font(font_size, True)
        now = pygame.time.get_ticks()
        
        for r in range(self.grid_size):
            for c in range(self.grid_size):
                val = self.board.grid[r][c]
                if val != EMPTY:
                    scale, alpha = 1, 255
                    for rr, cc, p, st in self.placed_anims:
                        if (rr, cc, p) == (r, c, val):
                            t = min(1, (now - st) / ANIM_MS)
                            scale = 0.6 + 0.4 * t
                            alpha = int(255 * t)
                            break
                    
                    txt = font_cell.render(val, True, X_COLOR if val == X else O_COLOR)
                    if scale != 1:
                        sz = txt.get_size()
                        txt = pygame.transform.smoothscale(txt, (int(sz[0] * scale), int(sz[1] * scale)))
                    txt.set_alpha(alpha)
                    screen.blit(txt, txt.get_rect(center=(start_x + c * cell_size + cell_size // 2,
                                                          start_y + r * cell_size + cell_size // 2)))
        
        # Hover
        if self.hover_cell and not self.end_modal:
            r, c = self.hover_cell
            if self.board.grid[r][c] == EMPTY:
                can_move = False
                if self.game_mode == "PvP":
                    can_move = True
                elif self.game_mode == "PvE":
                    is_human_turn = (self.current_player == X and self.first_player == "Human") or \
                                   (self.current_player == O and self.first_player == "AI")
                    can_move = is_human_turn
                
                if can_move:
                    rect = pygame.Rect(start_x + c * cell_size + 4, start_y + r * cell_size + 4, cell_size - 8, cell_size - 8)
                    s = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
                    pygame.draw.rect(s, (150, 255, 190, 40), s.get_rect(), border_radius=10)
                    screen.blit(s, rect.topleft)
    
    def add_shockwave(self, r, c):
        start_x, start_y, _ = self.grid_origin
        cell_size = self.cell_size
        cx = start_x + c * cell_size + cell_size // 2
        cy = start_y + r * cell_size + cell_size // 2
        self.effects.append({"type": "shock", "x": cx, "y": cy, "start": pygame.time.get_ticks(), "duration": SHOCK_DURATION})
    
    def draw_effects(self):
        now = pygame.time.get_ticks()
        alive = []
        for fx in self.effects:
            t = (now - fx["start"]) / fx["duration"]
            if t < 1.0:
                radius = int(10 + t * 50)
                alpha = int(180 * (1 - t))
                surf = pygame.Surface((radius * 2 + 4, radius * 2 + 4), pygame.SRCALPHA)
                pygame.draw.circle(surf, (*GRID_LINE, alpha), (radius + 2, radius + 2), radius, 3)
                screen.blit(surf, (fx["x"] - radius - 2, fx["y"] - radius - 2))
                alive.append(fx)
        self.effects = alive
    
    def cell_from_pos(self, pos):
        start_x, start_y, grid_size = self.grid_origin
        cell_size = self.cell_size
        x, y = pos
        if not (start_x <= x <= start_x + grid_size and start_y <= y <= start_y + grid_size):
            return None
        c = (x - start_x) // cell_size
        r = (y - start_y) // cell_size
        r = min(max(0, int(r)), self.grid_size - 1)
        c = min(max(0, int(c)), self.grid_size - 1)
        return r, c
    
    def human_move(self, r, c):
        if self.board.grid[r][c] != EMPTY or self.end_modal:
            return
        
        # Check if it's human's turn
        if self.game_mode == "PvP":
            pass  # Always allow
        elif self.game_mode == "PvE":
            is_human_turn = (self.current_player == X and self.first_player == "Human") or \
                           (self.current_player == O and self.first_player == "AI")
            if not is_human_turn:
                return
        else:  # EvE
            return  # No human moves
        
        self.board.place(r, c, self.current_player)
        self.placed_anims.append((r, c, self.current_player, pygame.time.get_ticks()))
        self.show_hint = False
        self.hint_move = None
        self.total_moves += 1
        
        winner = self.board.winner()
        if winner:
            self.end_round(winner)
            return
        
        if self.board.is_full():
            self.draws += 1
            self.end_round(None)
            return
        
        # Switch player
        self.current_player = O if self.current_player == X else X
        
        if self.game_mode == "PvP":
            player_num = "1" if self.current_player == X else "2"
            self.message = f"Player {player_num} ({self.current_player})'s turn"
        elif self.game_mode == "PvE":
            is_human_turn = (self.current_player == X and self.first_player == "Human") or \
                           (self.current_player == O and self.first_player == "AI")
            if is_human_turn:
                self.message = f"Your turn ({self.current_player})"
            else:
                self.message = f"AI thinking ({self.current_player})..."
                pygame.display.flip()
                self.schedule_ai_move()
    
    def end_round(self, winner):
        self.win_line = self.board.get_win_line()
        
        if winner == X:
            self.x_wins += 1
        elif winner == O:
            self.o_wins += 1
        
        if self.game_mode == "PvP":
            if winner:
                player_num = "1" if winner == X else "2"
                title = f"Player {player_num} ({winner}) Wins!"
            else:
                title = "Draw!"
        elif self.game_mode == "PvE":
            if winner:
                is_human_x = (self.first_player == "Human")
                is_winner_human = (winner == X and is_human_x) or (winner == O and not is_human_x)
                title = "You Win!" if is_winner_human else "AI Wins!"
            else:
                title = "Draw!"
        else:  # EvE
            if winner:
                ai_num = "1" if winner == X else "2"
                title = f"AI {ai_num} ({winner}) Wins!"
            else:
                title = "Draw!"
        
        self.end_modal = {"title": title}
        self.message = title
    
    def draw_modal(self):
        if not self.end_modal:
            return
        
        sw, sh = screen.get_width(), screen.get_height()
        overlay = pygame.Surface((sw, sh), pygame.SRCALPHA)
        overlay.fill(OVERLAY_BG)
        screen.blit(overlay, (0, 0))
        
        box = pygame.Rect(0, 0, 420, 230)
        box.center = (sw // 2, sh // 2)
        
        rounded_rect(screen, (12, 24, 14), box, 14)
        pygame.draw.rect(screen, GRID_FRAME, box, 2, border_radius=14)
        
        t = FONT_H1.render(self.end_modal["title"], True, WHITE)
        screen.blit(t, t.get_rect(center=(box.centerx, box.top + 60)))
        
        # Buttons
        btn_w, btn_h = 120, 44
        x = box.centerx - (btn_w * 1.5 + 20)
        y = box.bottom - 80
        
        self.modal_buttons = []
        for i, label in enumerate(["Restart", "Menu", "Quit"]):
            r = pygame.Rect(x + i * (btn_w + 20), y, btn_w, btn_h)
            rounded_rect(screen, BUTTON_IDLE, r, 10)
            pygame.draw.rect(screen, GRID_FRAME, r, 2, border_radius=10)
            screen.blit(FONT_BTN.render(label, True, WHITE), FONT_BTN.render(label, True, WHITE).get_rect(center=r.center))
            self.modal_buttons.append(r)
    
    def handle_modal_click(self, pos):
        for i, r in enumerate(self.modal_buttons):
            if r.collidepoint(pos):
                if i == 0:  # Restart
                    return "restart"
                elif i == 1:  # Menu
                    return "menu"
                else:  # Quit
                    pygame.quit()
                    sys.exit()
        return None
    
    def on_mouse_move(self, pos):
        self.hover_cell = self.cell_from_pos(pos)
        for btn in self.buttons:
            btn.update_hover(pos)
    
    def handle_mouse(self, pos):
        if self.end_modal:
            return self.handle_modal_click(pos)
        
        for btn in self.buttons:
            if btn.handle(pos):
                return None
        
        cell = self.cell_from_pos(pos)
        if cell:
            self.human_move(*cell)
        
        return None
    
    def update(self):
        now = pygame.time.get_ticks()
        self.placed_anims = [(r, c, p, st) for (r, c, p, st) in self.placed_anims if now - st < ANIM_MS]
    
    def run(self):
        while True:
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                elif e.type == pygame.MOUSEMOTION:
                    self.on_mouse_move(e.pos)
                elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                    action = self.handle_mouse(e.pos)
                    if action == "restart":
                        # Restart with same config
                        config = type('obj', (object,), {
                            'grid_size': self.grid_size,
                            'game_mode': self.game_mode,
                            'first_player': self.first_player,
                            'ai_difficulty': self.ai_difficulty,
                            'ai1_difficulty': self.ai1_difficulty,
                            'ai2_difficulty': self.ai2_difficulty,
                            'use_alpha_beta': self.alpha_beta
                        })()
                        return "restart", config
                    elif action == "menu":
                        return "menu", None
            
            draw_vertical_gradient(screen, (0, MARGIN_TOP, screen.get_width(), screen.get_height() - MARGIN_TOP), BG_TOP, BG_BOTTOM)
            
            self.update()
            self.draw_top()
            self.draw_left_panel()
            self.draw_right_panel()
            self.draw_grid()
            self.draw_effects()
            self.draw_modal()
            
            draw_cursor(screen, pygame.mouse.get_pos())
            
            pygame.display.flip()
            clock.tick(60)

# Main game loop
def main():
    state = "menu"
    menu = MainMenu()
    game = None
    
    while True:
        if state == "menu":
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                elif e.type == pygame.MOUSEMOTION:
                    menu.update(e.pos)
                elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                    action = menu.handle_click(e.pos)
                    if action == "start":
                        # Create config from menu
                        config = type('obj', (object,), {
                            'grid_size': menu.grid_size,
                            'game_mode': menu.game_mode,
                            'first_player': menu.first_player,
                            'ai_difficulty': menu.ai_difficulty,
                            'ai1_difficulty': menu.ai1_difficulty,
                            'ai2_difficulty': menu.ai2_difficulty,
                            'use_alpha_beta': menu.use_alpha_beta
                        })()
                        game = GameApp(config)
                        state = "game"
            
            menu.draw(screen)
            draw_cursor(screen, pygame.mouse.get_pos())
            pygame.display.flip()
            clock.tick(60)
        
        elif state == "game":
            action, config = game.run()
            if action == "restart":
                game = GameApp(config)
            elif action == "menu":
                state = "menu"
                menu = MainMenu()

if __name__ == "__main__":
    main()