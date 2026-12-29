import math


def calculate_magnitude(vector :list)->int:
    total = 0
    for value in vector:
        square_valued = value ** 2
        total += square_valued

    magnitude = math.sqrt(total)

    return magnitude


vector = [3, 4]

magnitude = calculate_magnitude(vector)

normalized_vector = []

for value in vector:

    normalized_value = value / magnitude

    normalized_vector.append(normalized_value)

print(normalized_vector)