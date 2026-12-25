from manim import *

class QuestNestExample(Scene):
    def construct(self):
        title = Text("QuestNest", font_size=44)
        formula = Text("3² + 4² = 5²", font_size=40).next_to(title, DOWN)
        self.play(Write(title), run_time=0.6)
        self.play(Write(formula), run_time=0.6)
        self.wait(0.4)
