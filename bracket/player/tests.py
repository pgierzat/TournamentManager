from django.test import TestCase
from player.services import get_winner_from_result

# Create your tests here.
class MatchGenerationTest(TestCase):
    def test_get_winner_from_result_team1_won(self):
        result = {
            "result": [2, 1], 
            "details": [
                {"result": [0, 1], "details": [{"result": [0, 1], "details": []}]}, 
                {"result": [1, 0], "details": [{"result": [1, 0], "details": []}]}, 
                {"result": [1, 0], "details": [{"result": [1, 0], "details": []}]}, 
            ]}
        winner = get_winner_from_result(result)
        self.assertEqual(winner, 1)
    def test_get_winner_from_result_team2_won(self):
        result = {
            "result": [0, 3], 
            "details": [
                {"result": [0, 1], "details": [{"result": [0, 1], "details": []}]}, 
                {"result": [0, 2], "details": [
                    {"result": [1, 3], "details": []}, 
                    {"result": [0, 2], "details": []}
                    ]}, 
                {"result": [1, 3], "details": [
                    {"result": [2, 1], "details": []}, 
                    {"result": [0, 2], "details": []},
                    {"result": [0, 1], "details": []},
                    {"result": [2, 4], "details": []}
                    ]}, 
            ]}
        winner = get_winner_from_result(result)
        self.assertEqual(winner, 2)

    def test_get_winner_from_result_draw(self):
        result = {
            "result": [1, 1], 
            "details": [
                {"result": [0, 1], "details": [{"result": [0, 1], "details": []}]}, 
                {"result": [1, 0], "details": [{"result": [3, 1], "details": []}]}, 
            ]}
        winner = get_winner_from_result(result)
        self.assertEqual(winner, 0)