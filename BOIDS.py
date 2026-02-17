import pygame, random, math
import matplotlib.pyplot as plt

pygame.init()
W, H = 900, 600
screen = pygame.display.set_mode((W, H))
clock = pygame.time.Clock()

# colors
PREY_C = (120,240,120) #verde
PRED_C = (240,120,120) #rosu
FOOD_C = (250,220,90) #galben
OBS_C  = (120,120,150) #gri
BG = (20,20,30) #negru

# params
FLOCK = True
NEI = 60
SEP = 20 #dist intre prazi
PREY_SPD = 2
PRED_SPD = 2.5

# simple obstacle list
obstacles = [(300,250,50), (550,350,60)]

def dist(a,b): return math.hypot(a[0]-b[0],a[1]-b[1])

#cand dai click stanga pe ecran apare manacre cu galben
class Food:
    def __init__(self,x,y): self.x,self.y=x,y
    def draw(self): pygame.draw.circle(screen,FOOD_C,(self.x,self.y),4)

class Agent:
    def __init__(self,x,y,speed,col):
        self.x,self.y=x,y
        ang=random.random()*6.28
        self.vx,self.vy=math.cos(ang),math.sin(ang)
        self.speed=speed
        self.col=col
        self.energy=50
        self.breeding_ticks=0
        self.mate=None

    def move(self):
        #miscare
        self.x+=self.vx*self.speed
        self.y+=self.vy*self.speed
        #daca iese din ecran il readuce inauntru si ii inverseaza directia ca sa ricoseze
        if self.x<0:
            self.x=0
            self.vx*=-1
        if self.x>W:
            self.x=W
            self.vx*=-1
        if self.y<0:
            self.y=0
            self.vy*=-1
        if self.y>H:
            self.y=H
            self.vy*=-1
        #evitarea obstacolelor, verifica daca e in raza cercului, daca e prea aproape e impins inapoi
        for ox,oy,r in obstacles:
            d=dist((self.x,self.y),(ox,oy))
            if d<r+25:
                dx=self.x-ox
                dy=self.y-oy
                #ajustam directia
                if d!=0:
                    self.vx+=dx/d
                    self.vy+=dy/d

class Prey(Agent):
    def __init__(self,x,y):
        super().__init__(x,y,PREY_SPD,PREY_C)
        self.energy=60

    def update(self,foods,preys,preds,pending_births):
        #scade energie pe parcurs, daca ajunge la 0 moare
        self.energy-=0.05
        if self.energy<=0: return

        #daca un pradator e aproape creste viteza ca sa fuga de el
        for pr in preds:
            d=dist((self.x,self.y),(pr.x,pr.y))
            if d<NEI:
                self.vx+=(self.x-pr.x)/d; self.vy+=(self.y-pr.y)/d

        #daca e aproape de manacare, mananca si creste energia
        for f in foods:
            if dist((self.x,self.y),(f.x,f.y))<8:
                self.energy+=30
                foods.remove(f)
                break

        #daca flock e activat prada se comporta in grupuri/BOIDS
        #se alineaza cu viteza altora
        #se aproprie de centrul grupului
        #dar pastreaza putina separare intre ei
        if FLOCK:
            aln=[0,0]; coh=[0,0]; sep_v=[0,0]; n=0
            for o in preys:
                if o==self: continue
                d=dist((self.x,self.y),(o.x,o.y))
                if d<NEI:
                    aln[0]+=o.vx; aln[1]+=o.vy
                    coh[0]+=o.x;  coh[1]+=o.y
                    if d<SEP:
                        sep_v[0]+=(self.x-o.x)/d; sep_v[1]+=(self.y-o.y)/d
                    n+=1
            if n>0:
                self.vx+=(aln[0]/n - self.vx)*0.05
                self.vy+=(aln[1]/n - self.vy)*0.05
                cx=coh[0]/n - self.x; cy=coh[1]/n - self.y
                self.vx+=cx*0.001; self.vy+=cy*0.001
                self.vx+=sep_v[0]*0.2; self.vy+=sep_v[1]*0.2

        #reproducerea
        if self.breeding_ticks>0:
            self.breeding_ticks-=1
            #creeaaza copilul
            if self.breeding_ticks==0 and self.mate:
                cx=(self.x+self.mate.x)/2
                cy=(self.y+self.mate.y)/2
                child=Prey(cx,cy)
                child.energy=30
                pending_births.append(child)
                self.energy-=30; self.mate.energy-=30
                self.mate.mate=None; self.mate=None
        else:
            #daca gaseste alta prada in apropiere cu energie maimare decat 35
            for other in preys:
                if other==self or other.energy<35 or other.breeding_ticks>0: continue
                if dist((self.x,self.y),(other.x,other.y))<20:
                    self.breeding_ticks=8; self.mate=other
                    other.breeding_ticks=8; other.mate=self
                    break

        #normalizeaza viteza pradei apeland metoda move
        m=math.hypot(self.vx,self.vy)
        if m!=0: self.vx/=m; self.vy/=m
        self.move()
    #deseneaza prada cu verde pe ecran
    def draw(self): pygame.draw.circle(screen,self.col,(int(self.x),int(self.y)),4)

class Pred(Agent):
    def __init__(self,x,y):
        super().__init__(x,y,PRED_SPD,PRED_C)
        self.energy=80
    #scade energie pe parcurs, daca ajunge la 0 moare
    def update(self,preys,pending_births):
        self.energy-=0.1
        if self.energy<=0: return

        # vaneaza prada cea mai apropiata cu functia min + dist
        if preys:
            p=min(preys,key=lambda x:dist((self.x,self.y),(x.x,x.y)))
            d=dist((self.x,self.y),(p.x,p.y))
            #isi schimba directia dupa prada
            if d>0:
                self.vx+=(p.x-self.x)/d*0.4
                self.vy+=(p.y-self.y)/d*0.4
            #mananca prada
            if d<10: preys.remove(p); self.energy+=40

        #reproducerea
        if self.breeding_ticks>0:
            self.breeding_ticks-=1
            if self.breeding_ticks==0 and self.mate:
                #face copil
                cx=(self.x+self.mate.x)/2
                cy=(self.y+self.mate.y)/2
                child=Pred(cx,cy)
                child.energy=40
                pending_births.append(child)
                #scad energie cand fac copil
                self.energy-=40; self.mate.energy-=40
                self.mate.mate=None; self.mate=None
        else:
            #daca nu se reproduc, cauta partener
            for other in preds:
                if other==self or other.energy<70 or other.breeding_ticks>0: continue
                if dist((self.x,self.y),(other.x,other.y))<25:
                    self.breeding_ticks=12; self.mate=other
                    other.breeding_ticks=12; other.mate=self
                    break

        #normalizeaza viteza si apeleaza metoda move
        m=math.hypot(self.vx,self.vy)
        if m!=0: self.vx/=m; self.vy/=m
        self.move()
    #deseneaza cu rosu prada pe harta
    def draw(self): pygame.draw.circle(screen,self.col,(int(self.x),int(self.y)),6)

#simularea

#initializez variabilele de pe ecran
foods=[Food(random.randint(0,W),random.randint(0,H)) for _ in range(60)] #40 de mancaruri
preys=[Prey(random.randint(0,W),random.randint(0,H)) for _ in range(30)] #30 de prazi
preds=[Pred(random.randint(0,W),random.randint(0,H)) for _ in range(4)] #4 pradatori

#vom calcula numarul de prazi si de praddatori pentru fiecare frame pentru a le putea urmari in grafic
pop_history_prey=[]
pop_history_pred=[]

def show_graphs():
    plt.plot(pop_history_prey,label="prey")
    plt.plot(pop_history_pred,label="pred")
    plt.legend()
    plt.show()

def draw_legend():
    legend = [
        ("Prey (Green Circle) - Press P to add", PREY_C),
        ("Predator (Red Circle) - Press O to add", PRED_C),
        ("FLOCK/BOIDS - Press F", (200, 200, 200)),
        ("Add Food - Click stanga", FOOD_C),
        ("Graf - Press G", (200, 200, 120))
    ]

    y = 10
    for text, color in legend:
        txt = FONT.render(text, True, color)
        screen.blit(txt, (10, y))
        y += 20

#bucla principala
pygame.display.set_caption("Predator-Prey Simulation")
FONT = pygame.font.SysFont(None, 24)
run=True
while run:
    clock.tick(60) #ruleaza la 60FPS
    pending_prey_births=[]
    pending_pred_births=[]
    #proceseaza comenzile primite de la tastatura/mouse
    for e in pygame.event.get():
        if e.type==pygame.QUIT: run=False
        if e.type==pygame.KEYDOWN:
            if e.key==pygame.K_f: FLOCK=not FLOCK #f activeaza FLOCK/BOIDS
            if e.key==pygame.K_p: preys.append(Prey(random.randint(0,W),random.randint(0,H))) #p pune prazi
            if e.key==pygame.K_o: preds.append(Pred(random.randint(0,W),random.randint(0,H))) #o pune pradatori
            if e.key==pygame.K_g: show_graphs() #g arata graful
        #click stanga pune mancare
        if e.type==pygame.MOUSEBUTTONDOWN and e.button==1:
            x,y=e.pos
            foods.append(Food(x,y))
    #actualizam prazile si eliminam prazile moarte
    for p in preys[:]: p.update(foods,preys,preds,pending_prey_births)
    preys=[p for p in preys if p.energy>0]+pending_prey_births

    #actualizeaza pradatorii si elimina pradatorii morti
    for pr in preds[:]: pr.update(preys,pending_pred_births)
    preds=[pr for pr in preds if pr.energy>0]+pending_pred_births

    #salvez populatia pentru grafic
    pop_history_prey.append(len(preys))
    pop_history_pred.append(len(preds))

    #deseneaza
    screen.fill(BG)
    for ox,oy,r in obstacles: pygame.draw.circle(screen,OBS_C,(ox,oy),r)
    for f in foods: f.draw()
    for p in preys: p.draw()
    for pr in preds: pr.draw()

    draw_legend()

    pygame.display.flip()



pygame.quit()
