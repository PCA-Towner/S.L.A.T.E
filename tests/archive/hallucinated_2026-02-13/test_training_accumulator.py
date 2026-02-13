# test_training_accumulator.py

import pytest
from slate.training_accumulator import TrainingAccumulator, InvalidDataError

def test_initialize_empty():
    ta = TrainingAccumulator()
    assert len(ta.data) == 0

def test_add_data_valid():
    ta = TrainingAccumulator()
    data = {"loss": 1.23, "accuracy": 0.9}
    ta.add_data(data)
    assert len(ta.data) == 1
    assert ta.data[0] == data

def test_add_data_invalid():
    ta = TrainingAccumulator()
    invalid_data = {"invalid_key": 1}
    with pytest.raises(InvalidDataError):
        ta.add_data(invalid_data)

def test_average_valid_data():
    ta = TrainingAccumulator()
    data = [
        {"loss": 1.23, "accuracy": 0.9},
        {"loss": 2.34, "accuracy": 0.85},
        {"loss": 1.76, "accuracy": 0.92}
    ]
    for d in data:
        ta.add_data(d)
    avg_loss, avg_acc = ta.average()
    assert abs(avg_loss - (1.23 + 2.34 + 1.76) / 3) < 0.001
    assert abs(avg_acc - (0.9 + 0.85 + 0.92) / 3) < 0.001

def test_average_no_data():
    ta = TrainingAccumulator()
    with pytest.raises(InvalidDataError):
        ta.average()