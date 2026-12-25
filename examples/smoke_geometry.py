from manim import Scene, Text, Circle, Write, Create
class Smoke(Scene):
    def construct(self):
        self.play(Write(Text('QuestNest')), run_time=0.6)
        self.play(Create(Circle().shift([0,-1,0])),run_time=0.6)
        self.wait(0.4)
