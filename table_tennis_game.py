import pygame
import sys
import random
import math
import numpy as np

pygame.init()
pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)

WIDTH = 800
HEIGHT = 600
FPS = 60

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GREEN = (0, 255, 0)
RED = (255, 0, 0)
BLUE = (0, 0, 255)
YELLOW = (255, 255, 0)

class Paddle:
    def __init__(self, x, y, width=15, height=80):
        self.rect = pygame.Rect(x, y, width, height)
        self.speed = 6
        self.color = WHITE
        
    def move_up(self):
        if self.rect.top > 0:
            self.rect.y -= self.speed
            
    def move_down(self):
        if self.rect.bottom < HEIGHT:
            self.rect.y += self.speed
            
    def draw(self, screen):
        pygame.draw.rect(screen, self.color, self.rect)
        pygame.draw.rect(screen, GREEN, self.rect, 2)

class Ball:
    def __init__(self, x, y, radius=10):
        self.x = x
        self.y = y
        self.radius = radius
        self.speed_x = random.choice([-5, 5])
        self.speed_y = random.choice([-3, 3])
        self.color = YELLOW
        self.trail = []
        
    def move(self):
        self.trail.append((self.x, self.y))
        if len(self.trail) > 10:
            self.trail.pop(0)
            
        self.x += self.speed_x
        self.y += self.speed_y
        
        if self.y - self.radius <= 0 or self.y + self.radius >= HEIGHT:
            self.speed_y = -self.speed_y
            return True  # 壁に当たったことを返す
        return False
            
    def reset(self):
        self.x = WIDTH // 2
        self.y = HEIGHT // 2
        self.speed_x = random.choice([-5, 5])
        self.speed_y = random.choice([-3, 3])
        self.trail = []
        
    def draw(self, screen):
        for i, pos in enumerate(self.trail):
            alpha = int(255 * (i / len(self.trail)) * 0.5)
            trail_color = (*self.color, alpha)
            trail_radius = self.radius * (i / len(self.trail))
            if trail_radius > 1:
                pygame.draw.circle(screen, self.color, (int(pos[0]), int(pos[1])), int(trail_radius))
                
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), self.radius)
        pygame.draw.circle(screen, WHITE, (int(self.x), int(self.y)), self.radius, 2)

class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("革新的なTable Tennis Game")
        self.clock = pygame.time.Clock()
        
        # Disable text input completely
        pygame.key.stop_text_input()
        
        self.player1 = Paddle(30, HEIGHT // 2 - 40)
        self.player2 = Paddle(WIDTH - 45, HEIGHT // 2 - 40)
        self.ball = Ball(WIDTH // 2, HEIGHT // 2)
        
        self.score1 = 0
        self.score2 = 0
        self.font = pygame.font.Font(None, 74)
        self.small_font = pygame.font.Font(None, 36)
        
        self.particles = []
        
        # AI opponent settings
        self.ai_enabled = True
        self.ai_level = 1  # 1=Easy, 2=Medium, 3=Hard
        self.current_stage = 1  # Current stage (1-3)
        self.wins_against_current_level = 0
        self.target_score = 11
        
        # AI behavior parameters
        self.ai_speed_multiplier = 0.7
        self.ai_reaction_delay = 5
        self.ai_prediction_accuracy = 0.3
        
        # サウンドエフェクトを生成
        self.sounds = self.create_sounds()
        
    def create_sounds(self):
        """プログラムで効果音を生成"""
        sounds = {}
        
        # パドルヒット音 - 短い高音
        paddle_hit = pygame.sndarray.make_sound(
            self.generate_tone(880, 0.1, 0.3)  # A5音、0.1秒
        )
        sounds['paddle_hit'] = paddle_hit
        
        # 壁バウンス音 - 中音
        wall_bounce = pygame.sndarray.make_sound(
            self.generate_tone(440, 0.08, 0.2)  # A4音、0.08秒
        )
        sounds['wall_bounce'] = wall_bounce
        
        # スコア音 - 上昇音
        score_sound = pygame.sndarray.make_sound(
            self.generate_sweep(220, 880, 0.5, 0.4)  # 220Hz→880Hz、0.5秒
        )
        sounds['score'] = score_sound
        
        # ゲームスタート音 - 下降音
        start_sound = pygame.sndarray.make_sound(
            self.generate_sweep(880, 220, 0.3, 0.3)  # 880Hz→220Hz、0.3秒
        )
        sounds['start'] = start_sound
        
        return sounds
    
    def generate_tone(self, frequency, duration, volume=0.5):
        """指定した周波数とデュレーションの音を生成"""
        import numpy as np
        sample_rate = 22050
        frames = int(duration * sample_rate)
        arr = np.zeros((frames, 2))
        
        for i in range(frames):
            # エンベロープ（音の減衰）を適用
            envelope = max(0, 1 - (i / frames) * 2)
            wave = volume * envelope * np.sin(2 * np.pi * frequency * i / sample_rate)
            arr[i] = [wave, wave]
        
        return (arr * 32767).astype(np.int16)
    
    def generate_sweep(self, start_freq, end_freq, duration, volume=0.5):
        """周波数スイープ音を生成"""
        import numpy as np
        sample_rate = 22050
        frames = int(duration * sample_rate)
        arr = np.zeros((frames, 2))
        
        for i in range(frames):
            # 周波数を線形補間
            progress = i / frames
            frequency = start_freq + (end_freq - start_freq) * progress
            # エンベロープを適用
            envelope = np.sin(np.pi * progress) * volume
            wave = envelope * np.sin(2 * np.pi * frequency * i / sample_rate)
            arr[i] = [wave, wave]
        
        return (arr * 32767).astype(np.int16)
    
    def create_particles(self, x, y, color):
        for _ in range(10):
            particle = {
                'x': x,
                'y': y,
                'vx': random.uniform(-3, 3),
                'vy': random.uniform(-3, 3),
                'life': 30,
                'color': color
            }
            self.particles.append(particle)
            
    def update_particles(self):
        for particle in self.particles[:]:
            particle['x'] += particle['vx']
            particle['y'] += particle['vy']
            particle['life'] -= 1
            if particle['life'] <= 0:
                self.particles.remove(particle)
                
    def draw_particles(self):
        for particle in self.particles:
            alpha = particle['life'] / 30.0
            size = int(3 * alpha)
            if size > 0:
                pygame.draw.circle(self.screen, particle['color'], 
                                 (int(particle['x']), int(particle['y'])), size)
    
    def check_collision(self):
        ball_rect = pygame.Rect(self.ball.x - self.ball.radius, 
                               self.ball.y - self.ball.radius,
                               self.ball.radius * 2, 
                               self.ball.radius * 2)
        
        if ball_rect.colliderect(self.player1.rect):
            if self.ball.speed_x < 0:
                self.ball.speed_x = -self.ball.speed_x * 1.05
                hit_pos = (self.ball.y - self.player1.rect.centery) / (self.player1.rect.height / 2)
                self.ball.speed_y += hit_pos * 2
                self.create_particles(self.ball.x, self.ball.y, GREEN)
                self.sounds['paddle_hit'].play()  # パドルヒット音
                
        if ball_rect.colliderect(self.player2.rect):
            if self.ball.speed_x > 0:
                self.ball.speed_x = -self.ball.speed_x * 1.05
                hit_pos = (self.ball.y - self.player2.rect.centery) / (self.player2.rect.height / 2)
                self.ball.speed_y += hit_pos * 2
                self.create_particles(self.ball.x, self.ball.y, GREEN)
                self.sounds['paddle_hit'].play()  # パドルヒット音
    
    def check_score(self):
        scored = False
        if self.ball.x < 0:
            self.score2 += 1
            self.create_particles(WIDTH // 2, HEIGHT // 2, RED)
            self.sounds['score'].play()
            self.ball.reset()
            scored = True
        elif self.ball.x > WIDTH:
            self.score1 += 1
            self.create_particles(WIDTH // 2, HEIGHT // 2, BLUE)
            self.sounds['score'].play()
            self.ball.reset()
            scored = True
            
        if scored:
            self.check_game_end()
    
    def draw_field(self):
        pygame.draw.line(self.screen, WHITE, (WIDTH // 2, 0), (WIDTH // 2, HEIGHT), 3)
        
        for i in range(0, HEIGHT, 20):
            pygame.draw.circle(self.screen, WHITE, (WIDTH // 2, i), 3)
    
    def draw_score(self):
        score_text = self.font.render(f"{self.score1}  {self.score2}", True, WHITE)
        score_rect = score_text.get_rect(center=(WIDTH // 2, 50))
        self.screen.blit(score_text, score_rect)
        
        # Display current stage and AI level
        stage_text = self.small_font.render(f"Stage {self.current_stage} - AI Level {self.ai_level}", True, WHITE)
        stage_rect = stage_text.get_rect(center=(WIDTH // 2, 100))
        self.screen.blit(stage_text, stage_rect)
        
        # Display target score
        target_text = self.small_font.render(f"First to {self.target_score} wins!", True, WHITE)
        target_rect = target_text.get_rect(center=(WIDTH // 2, 130))
        self.screen.blit(target_text, target_rect)
        
        instructions = self.small_font.render("Player: ↑/↓ or W/S | AI Opponent | Space: Reset", True, WHITE)
        inst_rect = instructions.get_rect(center=(WIDTH // 2, HEIGHT - 30))
        self.screen.blit(instructions, inst_rect)
    
    def handle_input(self):
        keys = pygame.key.get_pressed()
        
        # Player 1 controls (left paddle) - use arrow keys
        if keys[pygame.K_UP]:
            self.player1.move_up()
        if keys[pygame.K_DOWN]:
            self.player1.move_down()
        
        # Alternative controls for player 1
        if keys[pygame.K_w]:
            self.player1.move_up()
        if keys[pygame.K_s]:
            self.player1.move_down()
        
        # AI controls player2 automatically
        if self.ai_enabled:
            self.update_ai()
    
    def run(self):
        running = True
        
        # Disable text input events completely
        pygame.key.set_repeat()
        
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_SPACE:
                        self.score1 = 0
                        self.score2 = 0
                        self.ball.reset()
                        self.sounds['start'].play()
                    # Consume all other key events to prevent text input
                    else:
                        pass
                elif event.type == pygame.TEXTINPUT:
                    # Block all text input events
                    pass
            
            self.handle_input()
            wall_hit = self.ball.move()
            if wall_hit:
                self.sounds['wall_bounce'].play()  # 壁バウンス音
            self.check_collision()
            self.check_score()
            self.update_particles()
            
            self.screen.fill(BLACK)
            self.draw_field()
            self.player1.draw(self.screen)
            self.player2.draw(self.screen)
            self.ball.draw(self.screen)
            self.draw_particles()
            self.draw_score()
            
            pygame.display.flip()
            self.clock.tick(FPS)
        
        pygame.quit()
        sys.exit()
    
    def update_ai(self):
        """AI logic for controlling player2"""
        # Get AI parameters based on level
        if self.ai_level == 1:  # Easy
            speed_mult = 0.6
            reaction_delay = 8
            accuracy = 0.2
        elif self.ai_level == 2:  # Medium
            speed_mult = 0.8
            reaction_delay = 4
            accuracy = 0.5
        else:  # Hard
            speed_mult = 1.0
            reaction_delay = 2
            accuracy = 0.8
        
        # Simple AI: move towards ball with some delay and inaccuracy
        paddle_center = self.player2.rect.centery
        
        # Add prediction based on ball trajectory
        if self.ball.speed_x > 0:  # Ball moving towards AI
            future_y = self.ball.y + (self.ball.speed_y * reaction_delay)
            target_y = future_y + random.uniform(-30, 30) * (1 - accuracy)
        else:
            target_y = self.ball.y + random.uniform(-20, 20) * (1 - accuracy)
        
        # Move paddle towards target with AI speed
        if paddle_center < target_y - 10:
            self.player2.speed = int(6 * speed_mult)
            self.player2.move_down()
        elif paddle_center > target_y + 10:
            self.player2.speed = int(6 * speed_mult)
            self.player2.move_up()
    
    def check_game_end(self):
        """Check if game has ended and handle level progression"""
        if self.score1 >= self.target_score:
            # Player wins
            self.wins_against_current_level += 1
            self.level_up_ai()
            self.reset_game()
        elif self.score2 >= self.target_score:
            # AI wins - reset scores but keep current level
            self.reset_game()
    
    def level_up_ai(self):
        """Increase AI difficulty after player wins"""
        if self.ai_level < 3:
            self.ai_level += 1
        else:
            # Completed all levels in current stage
            if self.current_stage < 3:
                self.current_stage += 1
                self.ai_level = 1  # Reset to level 1 for new stage
            else:
                # Completed all stages - cycle back or stay at max
                self.ai_level = 3
    
    def reset_game(self):
        """Reset scores and ball position"""
        self.score1 = 0
        self.score2 = 0
        self.ball.reset()
        self.sounds['start'].play()

if __name__ == "__main__":
    game = Game()
    game.run()