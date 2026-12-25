from manim import *

class QuestNestExample(Scene):
    def construct(self):
        title = Text("QuestNest • Manim", font_size=44)
        formula = MathTex(r"3^2+4^2=5^2").next_to(title, DOWN)
        self.play(Write(title), run_time=0.7)
        self.play(Write(formula), run_time=0.7)
        self.wait(0.6)
