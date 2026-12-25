from shared.base_scene import LessonSceneBase

LESSON = {'lesson_number': 1,
 'title': 'Reading numbers to ten million',
 'grade': 6,
 'unit': '01 Number and Calculation',
 'foundation': 'Keep the method in mind as you work: Locate the millions, hundred thousands and ten '
               'thousands columns.',
 'learning': {'hook': 'How can a seven-digit number tell a story about its size?',
              'concept': 'In a whole number each place is ten times the place to its right. Read grouped '
                         'digits as millions, thousands and ones.',
              'hint': 'Locate the millions, hundred thousands and ten thousands columns.',
              'wrong': 'Method reminder: Locate the millions, hundred thousands and ten thousands columns.',
              'correction': 'In a whole number each place is ten times the place to its right. Read grouped '
                            'digits as millions, thousands and ones.',
              'q1': "A museum's digital counter shows 9,392,423. What is the value of the digit in the "
                    'hundred thousands place?',
              'a1': 'Count 5 places to the left of the ones column. The digit is 3; the place is worth '
                    '100,000. 3 × 100,000 = 300,000. Answer: 300000. The place-value chart shows the '
                    'contribution of that digit.',
              'q2': "A museum's digital counter shows 9,690,780. What is the value of the digit in the "
                    'millions place? Explain your method.',
              'a2': 'Count 6 places to the left of the ones column. The digit is 9; the place is worth '
                    '1,000,000. 9 × 1,000,000 = 9,000,000. Answer: 9000000. The place-value chart shows the '
                    'contribution of that digit.'},
 'demonstration': {'question': "A museum's digital counter shows 5,513,782. What is the value of the digit "
                               'in the hundreds place?',
                   'steps': ['Count 2 places to the left of the ones column.',
                             'The digit is 7; the place is worth 100.',
                             '7 × 100 = 700.'],
                   'answer': '700',
                   'check': 'The place-value chart shows the contribution of that digit.',
                   'visual_kind': 'place7',
                   'visual_data': {'number': '5513782', 'highlight': 2},
                   'math_steps': []},
 'examples': [{'question': "A museum's digital counter shows 5,812,139. What is the value of the digit in "
                           'the thousands place?',
               'steps': ['Count 3 places to the left of the ones column.',
                         'The digit is 2; the place is worth 1,000.',
                         '2 × 1,000 = 2,000.'],
               'answer': '2000',
               'check': 'The place-value chart shows the contribution of that digit.',
               'visual_kind': 'place7',
               'visual_data': {'number': '5812139', 'highlight': 3},
               'math_steps': [],
               'practice_mode': 'guided',
               'voiceover': "A museum's digital counter shows 5,812,139. What is the value of the digit in "
                            'the thousands place? Count 3 places to the left of the ones column. The digit '
                            'is 2; the place is worth 1,000. 2 times 1,000 equals 2,000. The result is 2000. '
                            'The place-value chart shows the contribution of that digit.'},
              {'question': "A museum's digital counter shows 6,110,496. What is the value of the digit in "
                           'the ten thousands place?',
               'steps': ['Count 4 places to the left of the ones column.',
                         'The digit is 1; the place is worth 10,000.',
                         '1 × 10,000 = 10,000.'],
               'answer': '10000',
               'check': 'The place-value chart shows the contribution of that digit.',
               'visual_kind': 'place7',
               'visual_data': {'number': '6110496', 'highlight': 4},
               'math_steps': [],
               'practice_mode': 'guided',
               'voiceover': "A museum's digital counter shows 6,110,496. What is the value of the digit in "
                            'the ten thousands place? Count 4 places to the left of the ones column. The '
                            'digit is 1; the place is worth 10,000. 1 times 10,000 equals 10,000. The result '
                            'is 10000. The place-value chart shows the contribution of that digit.'},
              {'question': "A museum's digital counter shows 6,408,853. What is the value of the digit in "
                           'the hundred thousands place?',
               'steps': ['Count 5 places to the left of the ones column.',
                         'The digit is 4; the place is worth 100,000.',
                         '4 × 100,000 = 400,000.'],
               'answer': '400000',
               'check': 'The place-value chart shows the contribution of that digit.',
               'visual_kind': 'place7',
               'visual_data': {'number': '6408853', 'highlight': 5},
               'math_steps': [],
               'practice_mode': 'guided',
               'voiceover': "A museum's digital counter shows 6,408,853. What is the value of the digit in "
                            'the hundred thousands place? Count 5 places to the left of the ones column. The '
                            'digit is 4; the place is worth 100,000. 4 times 100,000 equals 400,000. The '
                            'result is 400000. The place-value chart shows the contribution of that digit.'},
              {'question': "A museum's digital counter shows 6,707,210. What is the value of the digit in "
                           'the millions place?',
               'steps': ['Count 6 places to the left of the ones column.',
                         'The digit is 6; the place is worth 1,000,000.',
                         '6 × 1,000,000 = 6,000,000.'],
               'answer': '6000000',
               'check': 'The place-value chart shows the contribution of that digit.',
               'visual_kind': 'place7',
               'visual_data': {'number': '6707210', 'highlight': 6},
               'math_steps': [],
               'practice_mode': 'guided',
               'voiceover': "A museum's digital counter shows 6,707,210. What is the value of the digit in "
                            'the millions place? Count 6 places to the left of the ones column. The digit is '
                            '6; the place is worth 1,000,000. 6 times 1,000,000 equals 6,000,000. The result '
                            'is 6000000. The place-value chart shows the contribution of that digit.'},
              {'question': "A museum's digital counter shows 7,005,567. What is the value of the digit in "
                           'the hundreds place?',
               'steps': ['Count 2 places to the left of the ones column.',
                         'The digit is 5; the place is worth 100.',
                         '5 × 100 = 500.'],
               'answer': '500',
               'check': 'The place-value chart shows the contribution of that digit.',
               'visual_kind': 'place7',
               'visual_data': {'number': '7005567', 'highlight': 2},
               'math_steps': [],
               'practice_mode': 'guided',
               'voiceover': "A museum's digital counter shows 7,005,567. What is the value of the digit in "
                            'the hundreds place? Count 2 places to the left of the ones column. The digit is '
                            '5; the place is worth 100. 5 times 100 equals 500. The result is 500. The '
                            'place-value chart shows the contribution of that digit.'},
              {'question': "A museum's digital counter shows 7,303,924. What is the value of the digit in "
                           'the thousands place?',
               'steps': ['Count 3 places to the left of the ones column.',
                         'The digit is 3; the place is worth 1,000.',
                         '3 × 1,000 = 3,000.'],
               'answer': '3000',
               'check': 'The place-value chart shows the contribution of that digit.',
               'visual_kind': 'place7',
               'visual_data': {'number': '7303924', 'highlight': 3},
               'math_steps': [],
               'practice_mode': 'guided',
               'voiceover': "A museum's digital counter shows 7,303,924. What is the value of the digit in "
                            'the thousands place? Count 3 places to the left of the ones column. The digit '
                            'is 3; the place is worth 1,000. 3 times 1,000 equals 3,000. The result is 3000. '
                            'The place-value chart shows the contribution of that digit.'},
              {'question': "A museum's digital counter shows 7,642,281. What is the value of the digit in "
                           'the ten thousands place?',
               'steps': ['Count 4 places to the left of the ones column.',
                         'The digit is 4; the place is worth 10,000.',
                         '4 × 10,000 = 40,000.'],
               'answer': '40000',
               'check': 'The place-value chart shows the contribution of that digit.',
               'visual_kind': 'place7',
               'visual_data': {'number': '7642281', 'highlight': 4},
               'math_steps': [],
               'practice_mode': 'predict',
               'voiceover': "A museum's digital counter shows 7,642,281. What is the value of the digit in "
                            'the ten thousands place? Predict the first mathematical step before we '
                            'continue. Locate the millions, hundred thousands and ten thousands columns. '
                            'Count 4 places to the left of the ones column. The digit is 4; the place is '
                            'worth 10,000. 4 times 10,000 equals 40,000. The result is 40000. The '
                            'place-value chart shows the contribution of that digit.'},
              {'question': "A museum's digital counter shows 7,900,638. What is the value of the digit in "
                           'the hundred thousands place?',
               'steps': ['Count 5 places to the left of the ones column.',
                         'The digit is 9; the place is worth 100,000.',
                         '9 × 100,000 = 900,000.'],
               'answer': '900000',
               'check': 'The place-value chart shows the contribution of that digit.',
               'visual_kind': 'place7',
               'visual_data': {'number': '7900638', 'highlight': 5},
               'math_steps': [],
               'practice_mode': 'predict',
               'voiceover': "A museum's digital counter shows 7,900,638. What is the value of the digit in "
                            'the hundred thousands place? Predict the first mathematical step before we '
                            'continue. Locate the millions, hundred thousands and ten thousands columns. '
                            'Count 5 places to the left of the ones column. The digit is 9; the place is '
                            'worth 100,000. 9 times 100,000 equals 900,000. The result is 900000. The '
                            'place-value chart shows the contribution of that digit.'},
              {'question': "A museum's digital counter shows 8,198,995. What is the value of the digit in "
                           'the millions place?',
               'steps': ['Count 6 places to the left of the ones column.',
                         'The digit is 8; the place is worth 1,000,000.',
                         '8 × 1,000,000 = 8,000,000.'],
               'answer': '8000000',
               'check': 'The place-value chart shows the contribution of that digit.',
               'visual_kind': 'place7',
               'visual_data': {'number': '8198995', 'highlight': 6},
               'math_steps': [],
               'practice_mode': 'predict',
               'voiceover': "A museum's digital counter shows 8,198,995. What is the value of the digit in "
                            'the millions place? Predict the first mathematical step before we continue. '
                            'Locate the millions, hundred thousands and ten thousands columns. Count 6 '
                            'places to the left of the ones column. The digit is 8; the place is worth '
                            '1,000,000. 8 times 1,000,000 equals 8,000,000. The result is 8000000. The '
                            'place-value chart shows the contribution of that digit.'},
              {'question': "A museum's digital counter shows 8,497,352. What is the value of the digit in "
                           'the hundreds place?',
               'steps': ['Count 2 places to the left of the ones column.',
                         'The digit is 3; the place is worth 100.',
                         '3 × 100 = 300.'],
               'answer': '300',
               'check': 'The place-value chart shows the contribution of that digit.',
               'visual_kind': 'place7',
               'visual_data': {'number': '8497352', 'highlight': 2},
               'math_steps': [],
               'practice_mode': 'independent',
               'voiceover': "A museum's digital counter shows 8,497,352. What is the value of the digit in "
                            'the hundreds place? Try this one yourself. Pause the video if you need more '
                            'time. Locate the millions, hundred thousands and ten thousands columns. Count 2 '
                            'places to the left of the ones column. The digit is 3; the place is worth 100. '
                            '3 times 100 equals 300. The result is 300. The place-value chart shows the '
                            'contribution of that digit.'},
              {'question': "A museum's digital counter shows 8,795,709. What is the value of the digit in "
                           'the thousands place?',
               'steps': ['Count 3 places to the left of the ones column.',
                         'The digit is 5; the place is worth 1,000.',
                         '5 × 1,000 = 5,000.'],
               'answer': '5000',
               'check': 'The place-value chart shows the contribution of that digit.',
               'visual_kind': 'place7',
               'visual_data': {'number': '8795709', 'highlight': 3},
               'math_steps': [],
               'practice_mode': 'independent',
               'voiceover': "A museum's digital counter shows 8,795,709. What is the value of the digit in "
                            'the thousands place? Try this one yourself. Pause the video if you need more '
                            'time. Locate the millions, hundred thousands and ten thousands columns. Count 3 '
                            'places to the left of the ones column. The digit is 5; the place is worth '
                            '1,000. 5 times 1,000 equals 5,000. The result is 5000. The place-value chart '
                            'shows the contribution of that digit.'},
              {'question': "A museum's digital counter shows 9,094,066. What is the value of the digit in "
                           'the ten thousands place?',
               'steps': ['Count 4 places to the left of the ones column.',
                         'The digit is 9; the place is worth 10,000.',
                         '9 × 10,000 = 90,000.'],
               'answer': '90000',
               'check': 'The place-value chart shows the contribution of that digit.',
               'visual_kind': 'place7',
               'visual_data': {'number': '9094066', 'highlight': 4},
               'math_steps': [],
               'practice_mode': 'challenge',
               'voiceover': "A museum's digital counter shows 9,094,066. What is the value of the digit in "
                            'the ten thousands place? Pause the video, solve the problem, and explain your '
                            'reasoning. Locate the millions, hundred thousands and ten thousands columns. '
                            'Count 4 places to the left of the ones column. The digit is 9; the place is '
                            'worth 10,000. 9 times 10,000 equals 90,000. The result is 90000. The '
                            'place-value chart shows the contribution of that digit.'}],
 'knowledge_examples': [{'question': "A museum's digital counter shows 9,392,423. What is the value of the "
                                     'digit in the hundred thousands place?',
                         'steps': ['Count 5 places to the left of the ones column.',
                                   'The digit is 3; the place is worth 100,000.',
                                   '3 × 100,000 = 300,000.'],
                         'answer': '300000',
                         'check': 'The place-value chart shows the contribution of that digit.',
                         'visual_kind': 'place7',
                         'visual_data': {'number': '9392423', 'highlight': 5},
                         'math_steps': []},
                        {'question': "A museum's digital counter shows 9,690,780. What is the value of the "
                                     'digit in the millions place? Explain your method.',
                         'steps': ['Count 6 places to the left of the ones column.',
                                   'The digit is 9; the place is worth 1,000,000.',
                                   '9 × 1,000,000 = 9,000,000.'],
                         'answer': '9000000',
                         'check': 'The place-value chart shows the contribution of that digit.',
                         'visual_kind': 'place7',
                         'visual_data': {'number': '9690780', 'highlight': 6},
                         'math_steps': []}],
 'summary': 'In a whole number each place is ten times the place to its right. Read grouped digits as '
            'millions, thousands and ones.',
 'enhanced_learning': True}

class Grade6Lesson(LessonSceneBase):
    LESSON = LESSON
