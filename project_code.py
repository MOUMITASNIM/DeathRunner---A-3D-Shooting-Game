from OpenGL.GL import *
from OpenGL.GLU import *
from OpenGL.GLUT import *
import random
import math
import time

# OpenGL window and input management
window_width = 1200
window_height = 800
right_click_pending = False  # Track right click for camera toggle
left_click_pending = False   # Track left click for shooting
window_title = b"DeathRun Game"
running = True

# Key state tracking
key_states = {}                 
mouse_x = 0
mouse_y = 0
mouse_buttons = [False, False, False]  # Left, middle, right
mouse_click_pending = False  # Track pending mouse clicks

# Initialize GLUT
glutInit()
glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH)
glutInitWindowSize(window_width, window_height)
glutInitWindowPosition(100, 100)
glutCreateWindow(window_title)

# Initialize OpenGL
glEnable(GL_DEPTH_TEST)
glEnable(GL_LIGHTING)
glEnable(GL_LIGHT0)
glEnable(GL_COLOR_MATERIAL)
glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)

# Set up perspective
glMatrixMode(GL_PROJECTION)
glLoadIdentity()
gluPerspective(60, window_width/window_height, 0.1, 100.0)
glMatrixMode(GL_MODELVIEW)

# GLUT callbacks
def display():
    global running
    if running:
        # This will be called from the main game loop
        pass

def reshape(width, height):
    global window_width, window_height
    window_width = width
    window_height = height
    glViewport(0, 0, width, height)
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(60, width/height, 0.1, 100.0)
    glMatrixMode(GL_MODELVIEW)

def keyboard(key, x, y):
    global key_states, running
    key_char = key.decode('utf-8')
    key_states[key_char] = True


def keyboard_up(key, x, y):
    global key_states
    key_char = key.decode('utf-8')
    key_states[key_char] = False


def mouse(button, state, x, y):
    global mouse_x, mouse_y, mouse_buttons, mouse_click_pending, left_click_pending, right_click_pending
    mouse_x = x
    mouse_y = y
    if button == 0:  # Left button
        mouse_buttons[0] = (state == GLUT_DOWN)
        if state == GLUT_DOWN:
            mouse_click_pending = True
            left_click_pending = True
    elif button == 2:  # Right button
        mouse_buttons[2] = (state == GLUT_DOWN)
        if state == GLUT_DOWN:
            mouse_click_pending = True
            right_click_pending = True

def motion(x, y):
    global mouse_x, mouse_y
    mouse_x = x
    mouse_y = y

def passive_motion(x, y):
    global mouse_x, mouse_y
    mouse_x = x
    mouse_y = y

# Register callbacks
glutDisplayFunc(display)
glutReshapeFunc(reshape)
glutKeyboardFunc(keyboard)
glutKeyboardUpFunc(keyboard_up)
glutMouseFunc(mouse)
glutMotionFunc(motion)
glutPassiveMotionFunc(passive_motion)

# Timer for game loop
def timer(value):
    glutPostRedisplay()
    glutTimerFunc(16, timer, 0)  # ~60 FPS

glutTimerFunc(16, timer, 0)

# Keyboard constants
K_w = 'w'
K_a = 'a'
K_s = 's'
K_d = 'd'
K_q = 'q'
K_e = 'e'
K_f = 'f'
K_r = 'r'
K_CAPSLOCK = 'p'  # Use 'p' key for pause instead of capslock

# Constants
MAP_SIZE = 50
CELL = 2.0          # world units per cell
WALL_H = 3.0
PLAYER_H = 1.0      # eye height
ROT_SPEED = 2.5
SHOOT_INTERVAL = 0.5
BULLET_SPEED = 0.4
BULLET_RADIUS = 0.15
ENEMY_SPEED = 0.04
ENEMY_SHOOT_RANGE = 14.0
DAY_DURATION = 120   # seconds
NIGHT_DURATION = 120
WIN_W, WIN_H = 1200, 800
PLAYER_HEALTH = 100
ENEMY_HEALTH = 20
PLAYER_SPEED = 0.08


class Map:
    def __init__(self, game=None):
        self.game = game
        self.grid = [[0 for _ in range(MAP_SIZE)] for _ in range(MAP_SIZE)]
        self.rooms = []
        self.obstacles = {}
        self.generate_map()
        
    def generate_map(self):
        """Generate a 50x50 maze-like map using recursive backtracker."""
        g = [[1] * MAP_SIZE for _ in range(MAP_SIZE)]

        def carve(cx, cy):
            dirs = [(0, 2), (0, -2), (2, 0), (-2, 0)]
            random.shuffle(dirs)
            for dx, dy in dirs:
                nx, ny = cx + dx, cy + dy
                if 1 <= nx < MAP_SIZE - 1 and 1 <= ny < MAP_SIZE - 1 and g[ny][nx] == 1:
                    g[cy + dy // 2][cx + dx // 2] = 0
                    g[ny][nx] = 0
                    carve(nx, ny)

        # Start from (1,1)
        g[1][1] = 0
        carve(1, 1)

        # Widen some paths
        for _ in range(10):
            rx = random.randint(3, MAP_SIZE - 6)
            ry = random.randint(3, MAP_SIZE - 6)
            rw = random.randint(2, 4)
            rh = random.randint(2, 4)
            for iy in range(ry, ry + rh):
                for ix in range(rx, rx + rw):
                    g[iy][ix] = 0

        # Add safe rooms (interior=3, door=2)
        for _ in range(6):
            rx = random.randint(3, MAP_SIZE - 7)
            ry = random.randint(3, MAP_SIZE - 7)
            rw, rh = 3, 3
            # Carve interior
            for iy in range(ry, ry + rh):
                for ix in range(rx, rx + rw):
                    g[iy][ix] = 3
            
            # Add a door and connect it to path
            door_side = random.choice(['n', 's', 'e', 'w'])
            if door_side == 'n':
                g[ry-1][rx+1] = 2; g[ry-2][rx+1] = 0
            elif door_side == 's':
                g[ry+rh][rx+1] = 2; g[ry+rh+1][rx+1] = 0
            elif door_side == 'w':
                g[ry+1][rx-1] = 2; g[ry+1][rx-2] = 0
            elif door_side == 'e':
                g[ry+1][rx+rw] = 2; g[ry+1][rx+rw+1] = 0

        # Ensure center is open
        c = MAP_SIZE // 2
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                g[c + dy][c + dx] = 0

        self.grid = g
        
        # Add obstacles
        for r in range(MAP_SIZE):
            for c in range(MAP_SIZE):
                if self.grid[r][c] == 1:
                    # 0: Wall, 1: Pillar, 2: Stacked Boxes, 3: Tree
                    self.obstacles[(r, c)] = random.choices([0, 1, 2, 3], weights=[0.6, 0.15, 0.15, 0.1])[0]
    
    def cell_to_world(self, cx, cy):
        return cx * CELL + CELL / 2, cy * CELL + CELL / 2

    def dist2d(self, ax, az, bx, bz):
        return math.sqrt((ax - bx) ** 2 + (az - bz) ** 2)
    
    def is_walkable(self, x, z, entity_size=0.2, allowed_tiles=None):
        # Default allowed tiles for player: path (0), doors (2), room interior (3)
        if allowed_tiles is None:
            allowed_tiles = (0, 2, 3)
        
        # Check multiple points for better collision detection
        check_points = [
            (x, z),  # Center
            (x - entity_size/2, z - entity_size/2),  # Top-left
            (x + entity_size/2, z - entity_size/2),  # Top-right
            (x - entity_size/2, z + entity_size/2),  # Bottom-left
            (x + entity_size/2, z + entity_size/2),  # Bottom-right
        ]
        
        for check_x, check_z in check_points:
            grid_x = int(check_x / CELL)
            grid_z = int(check_z / CELL)
            
            if 0 <= grid_x < MAP_SIZE and 0 <= grid_z < MAP_SIZE:
                if self.grid[grid_z][grid_x] not in allowed_tiles:  # Not on allowed tile
                    return False
            else:
                return False  # Out of bounds
        
        return True  # All points are clear
    
    def draw_map(self, night):
        if night:
            glColor3f(0.12, 0.08, 0.15)
        else:
            glColor3f(0.55, 0.52, 0.48)

        # Floor
        glBegin(GL_QUADS)
        glNormal3f(0, 1, 0)
        glVertex3f(0, 0, 0)
        glVertex3f(MAP_SIZE * CELL, 0, 0)
        glVertex3f(MAP_SIZE * CELL, 0, MAP_SIZE * CELL)
        glVertex3f(0, 0, MAP_SIZE * CELL)
        glEnd()

        # Room Floors
        for row in range(MAP_SIZE):
            for col in range(MAP_SIZE):
                if self.grid[row][col] == 3:
                    if night:
                        glColor3f(0.1, 0.1, 0.2)
                    else:
                        glColor3f(0.45, 0.45, 0.5)
                    wx, wz = col * CELL, row * CELL
                    glBegin(GL_QUADS)
                    glNormal3f(0, 1, 0)
                    glVertex3f(wx, 0.01, wz)
                    glVertex3f(wx + CELL, 0.01, wz)
                    glVertex3f(wx + CELL, 0.01, wz + CELL)
                    glVertex3f(wx, 0.01, wz + CELL)
                    glEnd()

        for row in range(MAP_SIZE):
            for col in range(MAP_SIZE):
                cell_val = self.grid[row][col]
                wx = col * CELL
                wz = row * CELL
                
                if cell_val == 1:
                    obs_type = self.obstacles.get((row, col), 0)
                    self._draw_obstacle(wx, wz, obs_type, night)
                elif cell_val == 2:
                    # Door logic: Opens when player is close
                    if hasattr(self.game, 'player'):
                        d = self.dist2d(self.game.player.x, self.game.player.z, wx + CELL/2, wz + CELL/2)
                        if d > 3.5: # Closed
                            glColor3f(0.3, 0.15, 0.05) if night else glColor3f(0.5, 0.25, 0.1)
                            glPushMatrix()
                            glTranslatef(wx + CELL / 2, WALL_H / 2, wz + CELL / 2)
                            glScalef(CELL, WALL_H, CELL * 0.2)
                            self._draw_cube()
                            glPopMatrix()

    def _draw_obstacle(self, wx, wz, obs_type, night):
        glPushMatrix()
        glTranslatef(wx + CELL / 2, 0, wz + CELL / 2)
        
        if obs_type == 0:  # Solid Wall
            if night: glColor3f(0.08, 0.06, 0.12)
            else: glColor3f(0.35, 0.32, 0.28)
            glTranslatef(0, WALL_H / 2, 0)
            glScalef(CELL, WALL_H, CELL)
            self._draw_cube()
            
        elif obs_type == 1:  # Pillar
            if night: glColor3f(0.1, 0.1, 0.15)
            else: glColor3f(0.6, 0.6, 0.6)
            glRotatef(-90, 1, 0, 0)
            q = gluNewQuadric()
            gluCylinder(q, CELL*0.4, CELL*0.4, WALL_H, 12, 1)
            glPushMatrix()
            glTranslatef(0, 0, WALL_H)
            gluDisk(q, 0, CELL*0.4, 12, 1)
            glPopMatrix()
            gluDeleteQuadric(q)
            
        elif obs_type == 2:  # Stacked Boxes
            if night: glColor3f(0.15, 0.1, 0.05)
            else: glColor3f(0.4, 0.25, 0.1)
            glPushMatrix(); glTranslatef(0.2, 0.5, 0.2); self._draw_cube(); glPopMatrix()
            glPushMatrix(); glTranslatef(-0.3, 0.5, -0.3); self._draw_cube(); glPopMatrix()
            glPushMatrix(); glTranslatef(-0.1, 1.5, 0.0); self._draw_cube(); glPopMatrix()
            
        elif obs_type == 3:  # Tree
            if night: glColor3f(0.1, 0.05, 0.0)
            else: glColor3f(0.3, 0.15, 0.05)
            glPushMatrix()
            glRotatef(-90, 1, 0, 0)
            q = gluNewQuadric()
            gluCylinder(q, 0.2, 0.2, WALL_H * 0.6, 8, 1)
            glPopMatrix()
            
            if night: glColor3f(0.0, 0.1, 0.0)
            else: glColor3f(0.1, 0.4, 0.1)
            glPushMatrix()
            glTranslatef(0, WALL_H * 0.6, 0)
            gluSphere(q, 1.2, 10, 10)
            gluDeleteQuadric(q)
            glPopMatrix()
            
        glPopMatrix()

    def _draw_cube(self):
        glBegin(GL_QUADS)
        # Front
        glNormal3f(0, 0, 1)
        glVertex3f(-0.5, -0.5, 0.5); glVertex3f(0.5, -0.5, 0.5)
        glVertex3f(0.5, 0.5, 0.5);  glVertex3f(-0.5, 0.5, 0.5)
        # Back
        glNormal3f(0, 0, -1)
        glVertex3f(0.5, -0.5, -0.5); glVertex3f(-0.5, -0.5, -0.5)
        glVertex3f(-0.5, 0.5, -0.5); glVertex3f(0.5, 0.5, -0.5)
        # Left
        glNormal3f(-1, 0, 0)
        glVertex3f(-0.5, -0.5, -0.5); glVertex3f(-0.5, -0.5, 0.5)
        glVertex3f(-0.5, 0.5, 0.5);  glVertex3f(-0.5, 0.5, -0.5)
        # Right
        glNormal3f(1, 0, 0)
        glVertex3f(0.5, -0.5, 0.5); glVertex3f(0.5, -0.5, -0.5)
        glVertex3f(0.5, 0.5, -0.5); glVertex3f(0.5, 0.5, 0.5)
        # Top
        glNormal3f(0, 1, 0)
        glVertex3f(-0.5, 0.5, 0.5); glVertex3f(0.5, 0.5, 0.5)
        glVertex3f(0.5, 0.5, -0.5); glVertex3f(-0.5, 0.5, -0.5)
        # Bottom
        glNormal3f(0, -1, 0)
        glVertex3f(-0.5, -0.5, -0.5); glVertex3f(0.5, -0.5, -0.5)
        glVertex3f(0.5, -0.5, 0.5);  glVertex3f(-0.5, -0.5, 0.5)
        glEnd()

class Bullet:
    def __init__(self, x, z, angle, owner):
        self.x = x
        self.z = z
        self.angle = angle
        self.owner = owner  # 'player' or 'enemy'
        self.alive = True
        self.dx = math.sin(math.radians(angle))
        self.dz = -math.cos(math.radians(angle))

    def update(self, game_map):
        self.x += self.dx * BULLET_SPEED
        self.z += self.dz * BULLET_SPEED
        cx, cz = int(self.x / CELL), int(self.z / CELL)
        if cx < 0 or cz < 0 or cx >= MAP_SIZE or cz >= MAP_SIZE:
            self.alive = False
            return
        if game_map.grid[cz][cx] == 1:
            self.alive = False

    def draw(self, night):
        if not self.alive:
            return
        glPushMatrix()
        glTranslatef(self.x, PLAYER_H, self.z)
        # Bullet should remain straight/vertical, not rotate with travel direction
        
        if self.owner == 'player':
            glColor3f(1.0, 1.0, 0.0)
        else:
            glColor3f(1.0, 0.3, 0.0)
        
        # Draw cone-shaped bullet (pointy like actual bullet)
        q = gluNewQuadric()
        glPushMatrix()
        # Calculate correct direction based on original firing angle
        # Convert angle to radians and calculate direction
        dir_x = math.sin(math.radians(self.angle))
        dir_z = -math.cos(math.radians(self.angle))
        
        # Calculate yaw rotation to point in correct direction
        yaw = math.degrees(math.atan2(dir_x, dir_z))
        glRotatef(yaw, 0, 1, 0)
        
        # Rotate cone to point horizontally (remove the vertical rotation)
        gluCylinder(q, BULLET_RADIUS * 0.3, 0, BULLET_RADIUS * 2, 8, 1)  # Cone shape
        gluDeleteQuadric(q)
        glPopMatrix()
        glPopMatrix()

class Player:
    def __init__(self, x, z):
        self.x = x
        self.y = 0.5
        self.z = z
        self.angle = 0.0   # yaw degrees, 0=north(-z)
        self.health = PLAYER_HEALTH
        self.score = 0
        self.alive = True
        self.moving = False
        self.last_shot = 0
        self.third_person = False
        self.in_room = False
        self.room_timer = 0
        self.death_y = 0.5  # For falling animation
        self.death_falling = False
        self.death_time = 0  # Time when player died
        
    def move(self, keys, game_map):
        if not self.alive:
            # Start falling animation when dead
            if not self.death_falling:
                self.death_falling = True
            # Update falling animation
            if self.death_y > -0.5:  # Fall to ground
                self.death_y -= 0.02  # Fall speed
            return
            
        new_x, new_z = self.x, self.z
        self.moving = keys.get(K_w, False) or keys.get(K_a, False) or keys.get(K_s, False) or keys.get(K_d, False)
        
        # Calculate directional vectors once
        forward_x = math.sin(math.radians(self.angle))  # Use sin for X (east-west)
        forward_z = -math.cos(math.radians(self.angle))  # Use -cos for Z (north-south)
        left_x = math.sin(math.radians(self.angle - 90))
        left_z = -math.cos(math.radians(self.angle - 90))
        right_x = math.sin(math.radians(self.angle + 90))
        right_z = -math.cos(math.radians(self.angle + 90))
        
        if keys[K_w]:
            # Forward movement in direction player is facing
            new_x += forward_x * PLAYER_SPEED
            new_z += forward_z * PLAYER_SPEED
        if keys[K_s]:
            # Backward movement (opposite of forward)
            new_x -= forward_x * PLAYER_SPEED
            new_z -= forward_z * PLAYER_SPEED
        if keys[K_a]:
            # Left movement (perpendicular to facing)
            new_x += left_x * PLAYER_SPEED
            new_z += left_z * PLAYER_SPEED
        if keys[K_d]:
            # Right movement (perpendicular to facing)
            new_x += right_x * PLAYER_SPEED
            new_z += right_z * PLAYER_SPEED
            
        # Use proper collision detection with smaller entity size
        if game_map.is_walkable(new_x, new_z, entity_size=0.2):
            self.x = new_x
            self.z = new_z
            
        # Check room entry
        self.check_room_entry(game_map)
        
        # Health decrease in room after 10 seconds
        if self.in_room and self.room_timer > 10.0:
            self.health -= 0.016  # ~1 health per second at 60fps
            self.health = max(0, self.health)
            if self.health <= 0:
                self.alive = False
    
    def shoot(self):
        current_time = time.time()
        if current_time - self.last_shot > SHOOT_INTERVAL:
            self.last_shot = current_time
            return Bullet(self.x, self.z, self.angle, 'player')
        return None
    
    def check_room_entry(self, game_map):
        cx, cz = int(self.x / CELL), int(self.z / CELL)
        if game_map.grid[cz][cx] == 3:
            self.in_room = True
            self.room_timer += 0.016  # ~1/60 second per frame
        else:
            self.in_room = False
            self.room_timer = 0
    
    def draw(self, night):
        """Draw 3rd-person player body with shooter structure."""
        if not self.alive:
            # Draw dead player falling to ground
            glPushMatrix()
            glTranslatef(self.x, self.death_y, self.z)
            glRotatef(self.angle, 0, 1, 0)
            # Draw dead body in red using shooter structure
            glColor3f(0.5, 0.1, 0.1)
            # Simplified dead body
            glPushMatrix(); glTranslatef(0, 1.1, 0); glScalef(0.5, 0.7, 0.35); glutSolidCube(1); glPopMatrix()
            glPopMatrix()
            return
        
        if self.third_person:
            glPushMatrix()
            glTranslatef(self.x, 0.0, self.z)
            glRotatef(-self.angle, 0, 1, 0)

            # Walking animation - only when moving
            if self.moving:
                swing = math.sin(time.time() * 8) * 25.0
            else:
                swing = 0.0
            
            # Legs
            for side, sgn in [(-0.15, 1), (0.15, -1)]:
                glPushMatrix()
                glTranslatef(side, 0.7, 0)
                glRotatef(swing * sgn, 1, 0, 0)
                glTranslatef(0, -0.35, 0)
                glColor3f(0.9, 0.9, 0.9)  # White pants
                glPushMatrix(); glScalef(0.18, 0.7, 0.18); glutSolidCube(1); glPopMatrix()
                glColor3f(0.1, 0.1, 0.1)  # Black shoes
                glPushMatrix(); glTranslatef(0, -0.4, 0.05); glScalef(0.2, 0.15, 0.3); glutSolidCube(1); glPopMatrix()
                glPopMatrix()

            # Body - cyan torso
            glColor3f(0, 1, 1)
            glPushMatrix(); glTranslatef(0, 1.1, 0); glScalef(0.5, 0.7, 0.35); glutSolidCube(1); glPopMatrix()

            # Arms
            glColor3f(0.85, 0.7, 0.5)  # Skin color
            for side, sgn in [(-0.35, -1), (0.35, 1)]:
                glPushMatrix()
                glTranslatef(side, 1.35, 0)
                glRotatef(swing * sgn, 1, 0, 0)
                glTranslatef(0, -0.3, 0)
                glScalef(0.15, 0.6, 0.15); glutSolidCube(1)
                glPopMatrix()

            # Head
            glColor3f(0.85, 0.7, 0.5)
            glPushMatrix(); glTranslatef(0, 1.75, 0); glutSolidSphere(0.2, 12, 12); glPopMatrix()

            # Gun - pointing forward (-Z direction to match bullet spawn)
            glColor3f(0.2, 0.2, 0.2)
            glPushMatrix()
            glTranslatef(0.3, 1.1, 0.0)
            glRotatef(180, 0, 1, 0)  # Rotate cylinder to point forward (-Z)
            q = gluNewQuadric()
            gluCylinder(q, 0.06, 0.06, 0.6, 8, 1)
            gluDeleteQuadric(q)
            glPopMatrix()

            if night:
                glColor4f(0.3, 0.5, 1.0, 0.5)
                glPushMatrix()
                glTranslatef(0, 1.5, 0)
                q = gluNewQuadric()
                gluSphere(q, 0.5, 8, 8)
                gluDeleteQuadric(q)
                glPopMatrix()

            glPopMatrix()

class Enemy:
    _id_counter = 0

    def __init__(self, x, z, game_map):
        Enemy._id_counter += 1
        self.id = Enemy._id_counter
        self.x = x
        self.z = z
        self.angle = random.uniform(0, 360)
        self.health = ENEMY_HEALTH
        self.alive = True
        self.last_shot = 0
        self.patrol_timer = 0
        self.patrol_angle = random.uniform(0, 360)
        self.state = 'patrol'  # patrol | chase
        self.game_map = game_map

    def can_see(self, tx, tz, steps=30):
        """Simple ray-cast visibility check."""
        dx = (tx - self.x) / steps
        dz = (tz - self.z) / steps
        for i in range(steps):
            cx, cz = int((self.x + dx * i) / CELL), int((self.z + dz * i) / CELL)
            if cx < 0 or cz < 0 or cx >= MAP_SIZE or cz >= MAP_SIZE:
                return False
            if self.game_map.grid[cz][cx] == 1:
                return False
        return True

    def update(self, player, bullets, now):
        if not self.alive:
            return
        d = self.game_map.dist2d(self.x, self.z, player.x, player.z)
        sees = d < ENEMY_SHOOT_RANGE and self.can_see(player.x, player.z)

        # Always chase player from game start
        self.state = 'chase'
        # Face player
        desired = math.degrees(math.atan2(player.x - self.x, -(player.z - self.z)))
        diff = self.angle_diff(self.angle, desired)
        self.angle += max(-3, min(3, diff))
        
        # Shoot when can see player and in range
        if sees and now - self.last_shot > SHOOT_INTERVAL:
            bullets.append(Bullet(self.x, self.z, self.angle, 'enemy'))
            self.last_shot = now
        
        # Always move toward player if not too close
        if d > 3.0:
            ndx, ndz = self.normalize(player.x - self.x, player.z - self.z)
            self._try_move(ndx * ENEMY_SPEED, ndz * ENEMY_SPEED)

    def _try_move(self, dx, dz):
        nx = self.x + dx
        nz = self.z + dz
        # Use proper collision detection with smaller entity size
        # Enemies can only walk on path (0)
        if self.game_map.is_walkable(nx, nz, entity_size=0.2, allowed_tiles=(0,)):
            self.x = nx
            self.z = nz
            return True
        return False
    
    def normalize(self, dx, dz):
        l = math.sqrt(dx * dx + dz * dz)
        if l == 0:
            return 0, 0
        return dx / l, dz / l

    def angle_diff(self, a, b):
        d = (b - a + 360) % 360
        if d > 180:
            d -= 360
        return d
    
    def take_damage(self, damage):
        self.health -= damage
        if self.health <= 0:
            self.alive = False
    
    def draw(self, night):
        if not self.alive:
            return
        glPushMatrix()
        glTranslatef(self.x, 0, self.z)
        glRotatef(self.angle, 0, 1, 0)

        # Body - red & black
        glColor3f(0.8, 0.1, 0.1)
        glPushMatrix()
        glTranslatef(0, 1.1, 0)
        glScalef(0.5, 0.7, 0.3)
        q = gluNewQuadric()
        gluSphere(q, 0.5, 10, 10)
        gluDeleteQuadric(q)
        glPopMatrix()

        # Head
        glColor3f(0.6, 0.2, 0.2)
        glPushMatrix()
        glTranslatef(0, 1.9, 0)
        q = gluNewQuadric()
        gluSphere(q, 0.28, 10, 10)
        gluDeleteQuadric(q)
        glPopMatrix()

        # Legs
        glColor3f(0.15, 0.05, 0.05)
        for lx in [-0.15, 0.15]:
            glPushMatrix()
            glTranslatef(lx, 0.4, 0)
            glScalef(0.15, 0.8, 0.15)
            q = gluNewQuadric()
            gluCylinder(q, 0.5, 0.5, 1.0, 8, 1)
            gluDeleteQuadric(q)
            glPopMatrix()

        # Gun
        glColor3f(0.2, 0.2, 0.2)
        glPushMatrix()
        glTranslatef(0.3, 1.1, -0.3)
        glRotatef(-90, 1, 0, 0)
        q = gluNewQuadric()
        gluCylinder(q, 0.06, 0.06, 0.5, 8, 1)
        gluDeleteQuadric(q)
        glPopMatrix()

        if night:
            # Night light glow
            glColor4f(1.0, 0.3, 0.3, 0.6)
            glPushMatrix()
            glTranslatef(0, 1.5, 0)
            q = gluNewQuadric()
            gluSphere(q, 0.5, 8, 8)
            gluDeleteQuadric(q)
            glPopMatrix()

        glPopMatrix()

class Game:
    def __init__(self):
        # OpenGL window is already set up in global initialization
        # Additional OpenGL setup if needed
        glClearColor(0.1, 0.1, 0.2, 1.0)  # Dark blue background
        
        # Set up perspective (already done globally, but ensure it's correct)
        glMatrixMode(GL_PROJECTION)
        gluPerspective(75.0, WIN_W / WIN_H, 0.1, 300.0)
        glMatrixMode(GL_MODELVIEW)
        
        # Game objects
        self.game_map = Map(self)
        cx, cz = self.game_map.cell_to_world(MAP_SIZE // 2, MAP_SIZE // 2)
        self.player = Player(cx, cz)
        self.enemies = []
        self.bullets = []
        self.start_time = time.time()
        self.last_update_time = self.start_time
        self.game_over = False
        self.paused = False
        self.current_path = []  # Current pathfinding path
        self.path_target = None  # Target position for path
        self.last_minimap_click = None  # Store last minimap click coordinates
        self.enemies_killed = 0
        
        # Spawn initial enemies
        for _ in range(25):
            self.spawn_enemy()
    
    def spawn_enemy(self):
        attempts = 0
        while attempts < 200:
            ex = random.randint(2, MAP_SIZE - 3)
            ez = random.randint(2, MAP_SIZE - 3)
            if self.game_map.grid[ez][ex] == 0:
                wx, wz = self.game_map.cell_to_world(ex, ez)
                if self.game_map.dist2d(wx, wz, self.player.x, self.player.z) > 10:
                    self.enemies.append(Enemy(wx, wz, self.game_map))
                    return
            attempts += 1

    def required_enemies(self):
        s = self.player.score
        if s < 500:
            return 25  # Match initial spawn count
        return 25 + ((s - 500) // 100 + 1) * 2

    def elapsed(self):
        return time.time() - self.start_time

    def is_night(self):
        cycle = (DAY_DURATION + NIGHT_DURATION)
        t = self.elapsed() % cycle
        return t >= DAY_DURATION
        
    def restart_game(self):
        """Reset the game to initial state."""
        # Reset player
        cx, cz = self.game_map.cell_to_world(MAP_SIZE // 2, MAP_SIZE // 2)
        self.player = Player(cx, cz)
        
        # Reset enemies
        self.enemies = []
        for _ in range(25):
            self.spawn_enemy()
        
        # Reset bullets
        self.bullets = []
        
        # Reset game state
        self.start_time = time.time()
        self.last_update_time = self.start_time
        self.game_over = False
        self.enemies_killed = 0

        
    def handle_events(self):
        global key_states, mouse_x, mouse_y, mouse_buttons, mouse_click_pending, running, left_click_pending, right_click_pending
        

        
        # Left mouse button shoots (replaces G key)
        if left_click_pending:
            if self.player.alive:
                bullet = self.player.shoot()
                if bullet:
                    self.bullets.append(bullet)
            left_click_pending = False
        
        # Right mouse button toggles camera view (replaces V key)
        if right_click_pending:
            self.player.third_person = not self.player.third_person
            right_click_pending = False
        
        if key_states.get(K_r, False):
            self.restart_game()  # Allow restart anytime
            key_states[K_r] = False
        
        
        if key_states.get(K_CAPSLOCK, False):
            self.paused = not self.paused
            key_states[K_CAPSLOCK] = False
        
        if key_states.get(K_f, False):
            # F key for pathfinding - use stored minimap click or generate random
            if self.last_minimap_click:
                world_x, world_z, grid_x, grid_z = self.last_minimap_click
                print(f"F key: Using stored minimap click: world({world_x}, {world_z}) grid({grid_x}, {grid_z})")
                
                # Calculate path from player to stored minimap position
                path = self.find_path(self.player.x, self.player.z, world_x, world_z)
                if path:
                    self.current_path = path
                    self.path_target = (world_x, world_z)
                    print(f"F key: Path found with {len(path)} points to stored minimap location ({grid_x}, {grid_z})")
                else:
                    print("F key: No path found to stored minimap location")
            else:
                # F key fallback - set path to random walkable position
                print("F key: No minimap click stored, generating random path")
                attempts = 0
                while attempts < 100:
                    grid_x = random.randint(1, MAP_SIZE - 2)
                    grid_z = random.randint(1, MAP_SIZE - 2)
                    if self.game_map.grid[grid_z][grid_x] == 0:  # Walkable path
                        world_x = grid_x * CELL + CELL/2
                        world_z = grid_z * CELL + CELL/2
                        path = self.find_path(self.player.x, self.player.z, world_x, world_z)
                        if path:
                            self.current_path = path
                            self.path_target = (world_x, world_z)
                            print(f"F key: Random path found to ({grid_x}, {grid_z})")
                        break
                    attempts += 1
            key_states[K_f] = False
        
        # Handle mouse clicks - check for pending clicks
        if mouse_click_pending:
                # Handle map clicks for pathfinding
                
                # Check if click is on minimap
                mm_x, mm_y = WIN_W - 160, WIN_H - 160  # Top-right corner
                mm_size = 140
                cell_px = mm_size / MAP_SIZE
                
                print(f"Minimap bounds: ({mm_x}, {mm_y}) to ({mm_x + mm_size}, {mm_y + mm_size})")
                
                if mm_x <= mouse_x <= mm_x + mm_size and mm_y <= mouse_y <= mm_y + mm_size:
                    print("Click detected on minimap!")
                    # Click on minimap - convert minimap coordinates to world coordinates
                    rel_x = mouse_x - mm_x
                    rel_y = mouse_y - mm_y
                    grid_x = int(rel_x / cell_px)
                    grid_z = int(rel_y / cell_px)
                    
                    # Convert to world coordinates
                    world_x = grid_x * CELL + CELL/2
                    world_z = grid_z * CELL + CELL/2
                    
                    # Store the minimap click coordinates for F button usage
                    self.last_minimap_click = (world_x, world_z, grid_x, grid_z)
                    print(f"Stored minimap click: world({world_x}, {world_z}) grid({grid_x}, {grid_z})")
                    
                    # Check if clicked position is valid (walkable)
                    if 0 <= grid_x < MAP_SIZE and 0 <= grid_z < MAP_SIZE:
                        if self.game_map.grid[grid_z][grid_x] == 0:  # Only on paths
                            # Calculate path from player to clicked position
                            path = self.find_path(self.player.x, self.player.z, world_x, world_z)
                            if path:
                                self.current_path = path
                                self.path_target = (world_x, world_z)
                                print(f"Path found with {len(path)} points to ({grid_x}, {grid_z})")
                            else:
                                print("No path found to target")
                        else:
                            print("Target is not on a valid path")
                else:
                    print(f"Click NOT on minimap. Mouse: ({mouse_x}, {mouse_y}), Minimap: ({mm_x}, {mm_y}) to ({mm_x + mm_size}, {mm_y + mm_size})")
                    
                    # Try inverted Y coordinates
                    inverted_mouse_y = WIN_H - mouse_y
                    if mm_x <= mouse_x <= mm_x + mm_size and mm_y <= inverted_mouse_y <= mm_y + mm_size:
                        print("Click detected on minimap with inverted Y!")
                        # Click on minimap - convert minimap coordinates to world coordinates
                        rel_x = mouse_x - mm_x
                        rel_y = inverted_mouse_y - mm_y
                        grid_x = int(rel_x / cell_px)
                        grid_z = int(rel_y / cell_px)
                        
                        # Convert to world coordinates
                        world_x = grid_x * CELL + CELL/2
                        world_z = grid_z * CELL + CELL/2
                        
                        # Store the minimap click coordinates for F button usage
                        self.last_minimap_click = (world_x, world_z, grid_x, grid_z)
                        print(f"Stored minimap click (inverted Y): world({world_x}, {world_z}) grid({grid_x}, {grid_z})")
                        
                        # Check if clicked position is valid (walkable)
                        if 0 <= grid_x < MAP_SIZE and 0 <= grid_z < MAP_SIZE:
                            if self.game_map.grid[grid_z][grid_x] == 0:  # Only on paths
                                # Calculate path from player to clicked position
                                path = self.find_path(self.player.x, self.player.z, world_x, world_z)
                                if path:
                                    self.current_path = path
                                    self.path_target = (world_x, world_z)
                                    print(f"Path found with {len(path)} points to ({grid_x}, {grid_z})")
                                else:
                                    print("No path found to target")
                            else:
                                print("Target is not on a valid path - finding nearest walkable path")
                                # Find nearest walkable path
                                nearest_walkable = self.find_nearest_walkable(grid_x, grid_z)
                                if nearest_walkable:
                                    nearest_grid_x, nearest_grid_z = nearest_walkable
                                    nearest_world_x = nearest_grid_x * CELL + CELL/2
                                    nearest_world_z = nearest_grid_z * CELL + CELL/2
                                    
                                    # Store the corrected coordinates
                                    self.last_minimap_click = (nearest_world_x, nearest_world_z, nearest_grid_x, nearest_grid_z)
                                    print(f"Corrected to nearest walkable: world({nearest_world_x}, {nearest_world_z}) grid({nearest_grid_x}, {nearest_grid_z})")
                                    
                                    # Calculate path to nearest walkable position
                                    path = self.find_path(self.player.x, self.player.z, nearest_world_x, nearest_world_z)
                                    if path:
                                        self.current_path = path
                                        self.path_target = (nearest_world_x, nearest_world_z)
                                        print(f"Path found with {len(path)} points to corrected location ({nearest_grid_x}, {nearest_grid_z})")
                                    else:
                                        print("No path found to corrected location")
                                else:
                                    print("No reachable location found")
                        else:
                            print(f"Click NOT on minimap with inverted Y either. Inverted Y: {inverted_mouse_y}")
                            
                            # Clear mouse click state to prevent auto-repeat
                            mouse_click_pending = False
        
        # Handle continuous key presses for movement
        movement_keys = {}
        for key in [K_w, K_a, K_s, K_d]:
            movement_keys[key] = key_states.get(key, False)
        
        self.player.move(movement_keys, self.game_map)
        
        # Continuous player rotation while holding keys
        if key_states.get(K_q, False):
            self.player.angle = (self.player.angle - ROT_SPEED) % 360
        if key_states.get(K_e, False):
            self.player.angle = (self.player.angle + ROT_SPEED) % 360
    
    def update(self):
        if self.game_over or self.paused:
            return

        now = time.time()
        dt = now - self.last_update_time
        self.last_update_time = now
        night = self.is_night()
        p = self.player

        # Room Logic
        cx, cz = int(p.x / CELL), int(p.z / CELL)
        if self.game_map.grid[cz][cx] == 3:
            p.in_room = True
            p.room_timer += dt
        else:
            p.in_room = False
            p.room_timer = 0
        
        if p.room_timer > 10.0:
            p.health -= dt * 1.0  # Drain 1 health per second
            if p.health <= 0:
                p.alive = False
                p.death_time = time.time()
                self.game_over = True

        # Manual shooting only - auto-aim disabled
        # Player must use G key to shoot manually

        # Update enemies
        for en in self.enemies:
            en.update(p, self.bullets, now)

        # Update bullets
        for b in self.bullets:
            b.update(self.game_map)

        # Collision: player bullets hit enemies
        for b in self.bullets:
            if b.alive and b.owner == 'player':
                for en in self.enemies:
                    if en.alive and self.game_map.dist2d(b.x, b.z, en.x, en.z) < 0.5:
                        en.health -= 10
                        b.alive = False
                        if en.health <= 0:
                            en.alive = False
                            self.enemies_killed += 1
                            p.score += 100
                            p.health = min(100, p.health + 50)
                        break

        # Collision: enemy bullets hit player
        for b in self.bullets:
            if b.alive and b.owner == 'enemy':
                if self.game_map.dist2d(b.x, b.z, p.x, p.z) < 0.5:
                    p.health -= 10
                    b.alive = False
                    if p.health <= 0:
                        p.alive = False
                        p.death_time = time.time()
                        self.game_over = True

        # Cleanup dead bullets
        self.bullets = [b for b in self.bullets if b.alive]

        # Maintain enemy count
        alive = sum(1 for e in self.enemies if e.alive)
        need = self.required_enemies()
        for _ in range(need - alive):
            self.spawn_enemy()
    
    def draw(self):
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        glLoadIdentity()
        
        # 3D scene
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(75.0, WIN_W / WIN_H, 0.1, 300.0)
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()

        night = self.is_night()
        self.set_lighting(night)
        
        # Apply camera based on view mode
        if self.player.third_person:
            # Third person - use top-down camera
            self.set_camera()
        else:
            # First person - use direct view
            self.set_camera()
        
        # Draw map without rotation - camera should be fixed
        self.game_map.draw_map(night)

        # Draw bullets
        for b in self.bullets:
            b.draw(night)

        # Draw enemies
        for en in self.enemies:
            if en.alive:
                en.draw(night)

        # Draw pathfinding path
        self.draw_path(night)
        
        # Draw player in 3rd-person
        if self.player.third_person:
            self.player.draw(night)
            
        # Draw HUD
        self.draw_hud()
        
        # Draw minimap
        self.draw_minimap()
        
        # Buffer swapping is handled by glutSwapBuffers() in the display callback
    
    def find_nearest_walkable(self, grid_x, grid_z):
        """Find the nearest walkable grid position that has a valid path."""
        search_radius = 10  # Increased search radius
        
        for radius in range(1, search_radius + 1):
            # Check all positions in a square pattern around the target
            for dx in range(-radius, radius + 1):
                for dz in range(-radius, radius + 1):
                    check_x = grid_x + dx
                    check_z = grid_z + dz
                    
                    # Check if position is within bounds and walkable
                    if (0 <= check_x < MAP_SIZE and 0 <= check_z < MAP_SIZE and
                        self.game_map.grid[check_z][check_x] == 0):
                        
                        # Convert to world coordinates
                        world_x = check_x * CELL + CELL/2
                        world_z = check_z * CELL + CELL/2
                        
                        # Test if path exists to this position
                        test_path = self.find_path(self.player.x, self.player.z, world_x, world_z)
                        if test_path and len(test_path) > 0:
                            return (check_x, check_z)
        
        return None  # No walkable path found nearby
    
    def find_path(self, start_x, start_z, end_x, end_z):
        """A* pathfinding algorithm"""
        import heapq
        
        # Convert to grid coordinates
        start_gx, start_gz = int(start_x / CELL), int(start_z / CELL)
        end_gx, end_gz = int(end_x / CELL), int(end_z / CELL)
        
        # Check if start and end are valid
        if not (0 <= start_gx < MAP_SIZE and 0 <= start_gz < MAP_SIZE):
            return []
        if not (0 <= end_gx < MAP_SIZE and 0 <= end_gz < MAP_SIZE):
            return []
        if self.game_map.grid[start_gz][start_gx] != 0 or self.game_map.grid[end_gz][end_gx] != 0:
            return []
        
        # A* algorithm
        open_set = []
        heapq.heappush(open_set, (0, start_gx, start_gz))
        came_from = {}
        g_score = {(start_gx, start_gz): 0}
        f_score = {(start_gx, start_gz): self.heuristic(start_gx, start_gz, end_gx, end_gz)}
        
        while open_set:
            current = heapq.heappop(open_set)
            current_gx, current_gz = current[1], current[2]
            
            if current_gx == end_gx and current_gz == end_gz:
                # Reconstruct path
                path = []
                while (current_gx, current_gz) in came_from:
                    path.append((current_gx * CELL + CELL/2, current_gz * CELL + CELL/2))
                    current_gx, current_gz = came_from[(current_gx, current_gz)]
                path.reverse()
                return path
            
            # Check neighbors
            for dx, dz in [(0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (-1, 1), (1, -1), (-1, -1)]:
                neighbor_gx, neighbor_gz = current_gx + dx, current_gz + dz
                
                if not (0 <= neighbor_gx < MAP_SIZE and 0 <= neighbor_gz < MAP_SIZE):
                    continue
                if self.game_map.grid[neighbor_gz][neighbor_gx] != 0:  # Not walkable
                    continue
                
                # Calculate movement cost (diagonal moves cost more)
                move_cost = 1.414 if abs(dx) + abs(dz) == 2 else 1.0
                tentative_g_score = g_score[(current_gx, current_gz)] + move_cost
                
                if (neighbor_gx, neighbor_gz) not in g_score or tentative_g_score < g_score[(neighbor_gx, neighbor_gz)]:
                    came_from[(neighbor_gx, neighbor_gz)] = (current_gx, current_gz)
                    g_score[(neighbor_gx, neighbor_gz)] = tentative_g_score
                    f_score[(neighbor_gx, neighbor_gz)] = tentative_g_score + self.heuristic(neighbor_gx, neighbor_gz, end_gx, end_gz)
                    heapq.heappush(open_set, (f_score[(neighbor_gx, neighbor_gz)], neighbor_gx, neighbor_gz))
        
        return []  # No path found
    
    def heuristic(self, x1, z1, x2, z2):
        """Manhattan distance heuristic"""
        return abs(x1 - x2) + abs(z1 - z2)
    
    def draw_path(self, night):
        """Draw the current pathfinding path"""
        if not hasattr(self, 'current_path') or not self.current_path:
            return
        
        # Set path color
        if night:
            glColor3f(0.2, 0.8, 0.2)  # Bright green for night
        else:
            glColor3f(0.0, 1.0, 0.0)  # Green for day
        
        # Draw path as connected lines
        glLineWidth(3.0)
        glBegin(GL_LINE_STRIP)
        
        # Start from player position
        glVertex3f(self.player.x, 0.1, self.player.z)
        
        # Draw path points
        for x, z in self.current_path:
            glVertex3f(x, 0.1, z)
        
        glEnd()
        glLineWidth(1.0)
        
        # Draw path points as small spheres
        for x, z in self.current_path:
            glPushMatrix()
            glTranslatef(x, 0.2, z)
            q = gluNewQuadric()
            gluSphere(q, 0.1, 6, 6)
            gluDeleteQuadric(q)
            glPopMatrix()
    
    def set_camera(self):
        p = self.player
        if p.third_person:
            # Third person view - camera follows player from above
            dist = 8.0  # Distance behind player
            height = 12.0  # Camera height raised high to see over walls
            # Camera positioned behind player based on player's facing direction
            eye_x = p.x - math.sin(math.radians(p.angle)) * dist
            eye_y = height
            eye_z = p.z + math.cos(math.radians(p.angle)) * dist
            gluLookAt(eye_x, eye_y, eye_z,
                      p.x, PLAYER_H, p.z,  # Look at player head height
                      0, 1, 0)  # Standard up vector
        else:
            eye_x = p.x
            eye_z = p.z
            lx = p.x + math.sin(math.radians(p.angle)) * 10
            lz = p.z - math.cos(math.radians(p.angle)) * 10
            gluLookAt(eye_x, PLAYER_H, eye_z,
                      lx, PLAYER_H, lz,
                      0, 1, 0)


    def set_lighting(self, night):
        if night:
            glClearColor(0.005, 0.005, 0.02, 1)
            glLightfv(GL_LIGHT0, GL_AMBIENT, [0.3, 0.3, 0.35, 1.0])
            glLightfv(GL_LIGHT0, GL_DIFFUSE, [0.6, 0.6, 0.7, 1.0])
            # Maximum player torch
            glLightfv(GL_LIGHT1, GL_POSITION, [self.player.x, PLAYER_H + 0.5, self.player.z, 1.0])
            glLightfv(GL_LIGHT1, GL_DIFFUSE, [1.5, 1.5, 1.3, 1.0])
            glLightfv(GL_LIGHT1, GL_CONSTANT_ATTENUATION, [0.1])
            glLightfv(GL_LIGHT1, GL_LINEAR_ATTENUATION, [0.04])
            glLightfv(GL_LIGHT1, GL_QUADRATIC_ATTENUATION, [0.01])
            glEnable(GL_LIGHT1)
        else:
            glClearColor(0.53, 0.81, 0.98, 1)
            glLightfv(GL_LIGHT0, GL_AMBIENT, [0.4, 0.4, 0.35, 1.0])
            glLightfv(GL_LIGHT0, GL_DIFFUSE, [0.9, 0.85, 0.7, 1.0])
            glDisable(GL_LIGHT1)

        glLightfv(GL_LIGHT0, GL_POSITION, [MAP_SIZE * CELL / 2, 30.0, MAP_SIZE * CELL / 2, 1.0])

    def draw_hud(self):
        """2D overlay HUD."""
        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        gluOrtho2D(0, WIN_W, 0, WIN_H)
        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()
        glDisable(GL_LIGHTING)
        glDisable(GL_DEPTH_TEST)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

        p = self.player

        # Health bar background
        glColor3f(0.2, 0.0, 0.0)
        glBegin(GL_QUADS)
        glVertex2f(20, 20); glVertex2f(220, 20)
        glVertex2f(220, 45); glVertex2f(20, 45)
        glEnd()

        # Health bar fill
        hp_ratio = max(0, p.health / 100.0)
        glColor3f(0.1 + 0.8 * hp_ratio, 0.1 * hp_ratio, 0.1)
        glBegin(GL_QUADS)
        glVertex2f(20, 20); glVertex2f(20 + 200 * hp_ratio, 20)
        glVertex2f(20 + 200 * hp_ratio, 45); glVertex2f(20, 45)
        glEnd()

        # Score display
        glColor3f(1.0, 1.0, 0.2)
        glRasterPos2f(20, 60)
        score_str = f"SCORE: {p.score}  HP: {p.health}"
        for c in score_str:
            glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, ord(c))

        # Enemy count
        alive = sum(1 for e in self.enemies if e.alive)
        glColor3f(1.0, 0.4, 0.4)
        glRasterPos2f(20, 85)
        for c in f"ENEMIES: {alive}":
            glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, ord(c))

        # Day/Night indicator           
        night = self.is_night()
        cycle = DAY_DURATION + NIGHT_DURATION
        t = self.elapsed() % cycle
        remaining = int((NIGHT_DURATION - (t - DAY_DURATION)) if night else (DAY_DURATION - t))
        mode_str = f"{'NIGHT' if night else 'DAY'} {remaining}s"
        glColor3f(0.9, 0.9, 1.0) if night else glColor3f(1.0, 0.9, 0.3)
        glRasterPos2f(WIN_W - 380, WIN_H - 30)
        for c in mode_str:
            glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, ord(c))

        # Camera mode
        cam_str = "[RMB] 3RD PERSON" if p.third_person else "[RMB] 1ST PERSON"
        glColor3f(0.0, 0.0, 0.0)
        glRasterPos2f(WIN_W - 380, WIN_H - 55)
        for c in cam_str:
            glutBitmapCharacter(GLUT_BITMAP_HELVETICA_12, ord(c))

        # Controls reminder
        glColor3f(0.0, 0.0, 0.0)
        glRasterPos2f(20, WIN_H - 30)
        for c in "WASD=Move  Q/E=Rotate  LMB=Shoot  RMB=Camera":
            glutBitmapCharacter(GLUT_BITMAP_HELVETICA_12, ord(c))

        # Crosshair - only in first-person mode
        if not self.player.third_person:
            cx, cy = WIN_W // 2, WIN_H // 2
            glColor3f(1, 1, 1)
            glLineWidth(2)
            glBegin(GL_LINES)
            glVertex2f(cx - 10, cy); glVertex2f(cx + 10, cy)
            glVertex2f(cx, cy - 10); glVertex2f(cx, cy + 10)
            glEnd()

        # Pause indicator
        if self.paused and not self.game_over:
            glColor4f(0.0, 0.0, 0.0, 0.5)
            glBegin(GL_QUADS)
            glVertex2f(WIN_W // 2 - 150, WIN_H // 2 + 50)
            glVertex2f(WIN_W // 2 + 150, WIN_H // 2 + 50)
            glVertex2f(WIN_W // 2 + 150, WIN_H // 2 - 50)
            glVertex2f(WIN_W // 2 - 150, WIN_H // 2 - 50)
            glEnd()
            
            glColor3f(1.0, 1.0, 0.0)
            glRasterPos2f(WIN_W // 2 - 40, WIN_H // 2)
            for c in "PAUSED":
                glutBitmapCharacter(GLUT_BITMAP_TIMES_ROMAN_24, ord(c))
            


        # Game over - Score Card
        if self.game_over:
            # Dark overlay
            glColor4f(0.0, 0.0, 0.0, 0.7)
            glBegin(GL_QUADS)
            glVertex2f(0, 0); glVertex2f(WIN_W, 0)
            glVertex2f(WIN_W, WIN_H); glVertex2f(0, WIN_H)
            glEnd()
            
            # Score card background
            glColor4f(0.1, 0.1, 0.2, 0.9)
            glBegin(GL_QUADS)
            glVertex2f(WIN_W // 2 - 200, WIN_H // 2 + 100)
            glVertex2f(WIN_W // 2 + 200, WIN_H // 2 + 100)
            glVertex2f(WIN_W // 2 + 200, WIN_H // 2 - 100)
            glVertex2f(WIN_W // 2 - 200, WIN_H // 2 - 100)
            glEnd()
            
            # Title
            glColor3f(1.0, 0.2, 0.2)
            glRasterPos2f(WIN_W // 2 - 60, WIN_H // 2 + 60)
            for c in "GAME OVER":
                glutBitmapCharacter(GLUT_BITMAP_TIMES_ROMAN_24, ord(c))
            
            # Score
            glColor3f(1.0, 1.0, 0.0)
            glRasterPos2f(WIN_W // 2 - 80, WIN_H // 2 + 20)
            for c in f"FINAL SCORE: {p.score}":
                glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, ord(c))
            
            # Time survived (stops at death)
            if p.death_time > 0:
                time_survived = int(p.death_time - self.start_time)
            else:
                time_survived = int(self.elapsed())
            glColor3f(0.8, 0.8, 0.8)
            glRasterPos2f(WIN_W // 2 - 90, WIN_H // 2 - 10)
            for c in f"TIME SURVIVED: {time_survived}s":
                glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, ord(c))
            
            # Enemies defeated
            enemies_defeated = self.enemies_killed
            glColor3f(0.8, 0.8, 0.8)
            glRasterPos2f(WIN_W // 2 - 100, WIN_H // 2 - 40)
            for c in f"ENEMIES DEFEATED: {enemies_defeated}":
                glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, ord(c))
            
            # Restart option
            glColor3f(1.0, 1.0, 1.0)
            glRasterPos2f(WIN_W // 2 - 80, WIN_H // 2 - 70)
            for c in "Press R to restart":
                glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, ord(c))
            
            # Continue message
            glColor3f(0.6, 0.9, 0.6)
            glRasterPos2f(WIN_W // 2 - 120, WIN_H // 2 - 90)
            for c in "Or observe the maze continue":
                glutBitmapCharacter(GLUT_BITMAP_HELVETICA_12, ord(c))



        glDisable(GL_BLEND)
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_LIGHTING)
        glPopMatrix()
        glMatrixMode(GL_PROJECTION)
        glPopMatrix()
        glMatrixMode(GL_MODELVIEW)
    
    def draw_minimap(self):
        """Small 2D minimap in corner."""
        glMatrixMode(GL_PROJECTION)
        glPushMatrix(); glLoadIdentity()
        gluOrtho2D(0, WIN_W, 0, WIN_H)
        glMatrixMode(GL_MODELVIEW)
        glPushMatrix(); glLoadIdentity()
        glDisable(GL_LIGHTING); glDisable(GL_DEPTH_TEST)

        mm_x, mm_y = WIN_W - 160, WIN_H - 160  # Top-right corner
        mm_size = 140
        cell_px = mm_size / MAP_SIZE

        # Background
        glColor4f(0, 0, 0, 0.6)
        glBegin(GL_QUADS)
        glVertex2f(mm_x, mm_y); glVertex2f(mm_x + mm_size, mm_y)
        glVertex2f(mm_x + mm_size, mm_y + mm_size); glVertex2f(mm_x, mm_y + mm_size)
        glEnd()

        for row in range(MAP_SIZE):
            for col in range(MAP_SIZE):
                if self.game_map.grid[row][col] == 1:
                    glColor3f(0.5, 0.5, 0.5)
                    glBegin(GL_QUADS)
                    x0 = mm_x + col * cell_px
                    y0 = mm_y + row * cell_px
                    glVertex2f(x0, y0); glVertex2f(x0 + cell_px, y0)
                    glVertex2f(x0 + cell_px, y0 + cell_px); glVertex2f(x0, y0 + cell_px)
                    glEnd()

        # Player dot
        px = mm_x + (self.player.x / CELL) * cell_px
        py = mm_y + (self.player.z / CELL) * cell_px
        glColor3f(0.2, 0.5, 1.0)
        glPointSize(5)
        glBegin(GL_POINTS); glVertex2f(px, py); glEnd()

        # Enemy dots
        for en in self.enemies:
            if en.alive:
                ex = mm_x + (en.x / CELL) * cell_px
                ey = mm_y + (en.z / CELL) * cell_px
                glColor3f(1.0, 0.2, 0.2)
                glBegin(GL_POINTS); glVertex2f(ex, ey); glEnd()

        # Draw path on minimap
        if hasattr(self, 'current_path') and self.current_path:
            glColor3f(0.0, 1.0, 0.0)  # Green path
            glLineWidth(2.0)
            glBegin(GL_LINE_STRIP)
            
            # Start from player position
            glVertex2f(px, py)
            
            # Draw path points
            for x, z in self.current_path:
                path_x = mm_x + (x / CELL) * cell_px
                path_y = mm_y + (z / CELL) * cell_px
                glVertex2f(path_x, path_y)
            
            glEnd()
            glLineWidth(1.0)
            
            # Draw target marker
            if hasattr(self, 'path_target') and self.path_target:
                target_x, target_z = self.path_target
                target_px = mm_x + (target_x / CELL) * cell_px
                target_py = mm_y + (target_z / CELL) * cell_px
                glColor3f(1.0, 1.0, 0.0)  # Yellow target
                glPointSize(4)
                glBegin(GL_POINTS); glVertex2f(target_px, target_py); glEnd()

        # Draw directional guidance
        self.draw_directional_guidance(mm_x, mm_y, mm_size, cell_px)

        glEnable(GL_DEPTH_TEST); glEnable(GL_LIGHTING)
        glPopMatrix()
        glMatrixMode(GL_PROJECTION); glPopMatrix()
        glMatrixMode(GL_MODELVIEW)
    
    def draw_directional_guidance(self, mm_x, mm_y, mm_size, cell_px):
        """Draw directional guidance text on minimap"""
        if not hasattr(self, 'current_path') or not self.current_path:
            return
        
        # Get next path point
        if len(self.current_path) > 0:
            next_x, next_z = self.current_path[0]
            
            # Calculate direction to next point
            dx = next_x - self.player.x
            dz = next_z - self.player.z
            
            # Determine direction
            direction = ""
            if abs(dx) > abs(dz):
                if dx > 0:
                    direction = "RIGHT →"
                else:
                    direction = "← LEFT"
            else:
                if dz > 0:
                    direction = "FORWARD ↑"
                else:
                    direction = "BACKWARD ↓"
            
            # Draw direction text
            glColor3f(1.0, 1.0, 1.0)
            glRasterPos2f(mm_x + 5, mm_y + mm_size - 10)
            for c in direction:
                glutBitmapCharacter(GLUT_BITMAP_HELVETICA_10, ord(c))
            
            # Draw distance to target
            if hasattr(self, 'path_target') and self.path_target:
                target_x, target_z = self.path_target
                distance = math.sqrt((target_x - self.player.x)**2 + (target_z - self.player.z)**2)
                dist_text = f"Dist: {distance:.1f}"
                glRasterPos2f(mm_x + 5, mm_y + mm_size - 25)
                for c in dist_text:
                    glutBitmapCharacter(GLUT_BITMAP_HELVETICA_10, ord(c))
    
    def run(self):
        global running
        
        # Set up the display callback
        def game_display():
            if running:
                self.handle_events()
                self.update()
                self.draw()
                glutSwapBuffers()
        
        glutDisplayFunc(game_display)
        
        # Start the GLUT main loop
        glutMainLoop()



if __name__ == "__main__":
    game = Game()
    game.run()