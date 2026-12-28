export const SAMPLES = [
  {
    id: 'logic_bug',
    label: 'LogicBug',
    code: `def calculate_sum(numbers):
    total = 0
    for num in numbers:
        total + num
    return total
`,
    testCode: `from student_code import calculate_sum

def test_calculate_sum():
    assert calculate_sum([1, 2, 3, 4, 5]) == 15
`,
  },
  {
    id: 'syntax_error',
    label: 'SyntaxError',
    code: `def calculate_total(price, tax)
    return price + tax
`,
    testCode: `from student_code import calculate_total

def test_calculate_total():
    assert calculate_total(10, 2) == 12
`,
  },
  {
    id: 'index_error',
    label: 'IndexError',
    code: `def get_last(numbers):
    return numbers[len(numbers)]

print(get_last([10, 20, 30]))
`,
    testCode: `from student_code import get_last

def test_get_last():
    assert get_last([10, 20, 30]) == 30
`,
  },
  {
    id: 'type_error',
    label: 'TypeError',
    code: `def display_age(age):
    return "Age: " + age

print(display_age(25))
`,
    testCode: `from student_code import display_age

def test_display_age():
    assert display_age(25) == "Age: 25"
`,
  },
  {
    id: 'clean',
    label: 'Clean',
    code: `def add(a, b):
    return a + b
`,
    testCode: `from student_code import add

def test_add():
    assert add(2, 3) == 5
`,
  },
];

export const DEFAULT_SAMPLE_ID = 'logic_bug';

export const getSampleById = (id) => SAMPLES.find((sample) => sample.id === id);
