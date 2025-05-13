import unittest
from bracket.player.generator.bracket_generator import BracketGenerator
from bracket.player.generator.exceptions import NotEnoughTeamsToGenerateBracketError, DuplicateTeamsIdsError

class TestBracketGenerator(unittest.TestCase):
    def setUp(self):
        self.teams = [1, 2, 3, 4, 5, 6, 7, 8, 9, ]
        self.seeded = [1, 2, 3, 4]
        self.not_seeded = [5, 6, 7, 8]
        
    def test_init_with_valid_teams(self):
        generator = BracketGenerator(self.teams)
        self.assertEqual(generator.no_teams, 8)
        self.assertFalse(generator.seeded)
        
    def test_init_with_duplicate_teams(self):
        teams = [1, 2, 2, 3]
        with self.assertRaises(DuplicateTeamsIdsError):
            BracketGenerator(teams)
            
    def test_init_with_not_enough_teams(self):
        teams = [1, 2]
        with self.assertRaises(NotEnoughTeamsToGenerateBracketError):
            BracketGenerator(teams)
            
    def test_seeded_bracket_generation_without_byes(self):
        generator = BracketGenerator(self.teams, seeded=True)
        bracket = generator.generate()
        
        used_seeded_teams = []
        used_not_seeded_teams = []
        for match in bracket:
            # Check if each match has correct size (1 or 2 teams)
            self.assertIn(len(match), [1, 2])

            used_seeded_teams.append(match[0])

            if len(match) == 2:
                used_not_seeded_teams.append(match[1])

        # Check if all teams are used and every match has seeded a not seeded team
        self.assertEqual(sorted(used_seeded_teams), sorted(self.seeded))
        self.assertEqual(sorted(used_not_seeded_teams), sorted(self.not_seeded))
        
        # Check if each match has correct size (1 or 2 teams)
        for match in bracket:
            self.assertIn(len(match), [1, 2])

    def test_seeded_bracket_generation_with_byes(self):
        teams = [1, 2, 3, 4, 5, 6, 7, 8, 9]
        used_seeded_teams

        generator = BracketGenerator(self.teams, seeded=True)
        bracket = generator.generate()
        
        used_seeded_teams = []
        used_not_seeded_teams = []
        for match in bracket:
            # Check if each match has correct size (1 or 2 teams)
            self.assertIn(len(match), [1, 2])

            used_seeded_teams.append(match[0])

            if len(match) == 2:
                used_not_seeded_teams.append(match[1])

        # Check if all teams are used and every match has seeded a not seeded team
        self.assertEqual(sorted(used_seeded_teams), sorted(self.seeded))
        self.assertEqual(sorted(used_not_seeded_teams), sorted(self.not_seeded))
        
        # Check if each match has correct size (1 or 2 teams)
        for match in bracket:
            self.assertIn(len(match), [1, 2])

            
        
    def test_non_seeded_bracket_generation_without_byes(self):
        teams = list(range(1, 17))

        generator = BracketGenerator(teams)
        bracket = generator.generate()

        used_teams = []

        for match in bracket:
            # Check if each match has correct size (1 or 2 teams)
            self.assertEquals(len(match), 2)

            used_teams.append(match[0])
            used_teams.append(match[1])

        # Check if all teams are used and every match has seeded a not seeded team
        self.assertEqual(sorted(used_teams), sorted(teams))

    def test_non_seeded_bracket_generation_with_byes(self):
        teams = list(range(1, 25))

        generator = BracketGenerator(teams)
        bracket = generator.generate()

        used_teams = []

        for match in bracket:
            # Check if each match has correct size (1 or 2 teams)
            self.assertIn(len(match), [1, 2])

            used_teams.append(match[0])
            if len(match) == 2:
                used_teams.append(match[1])

        # Check if all teams are used and every match has seeded a not seeded team
        self.assertEqual(sorted(used_teams), sorted(teams))
    
    def test_calculate_bracket_shape_without_byes(self):
        teams = list(range(1, 17))

        generator = BracketGenerator(self.teams)
        shape = generator.calculate_bracket_shape(len(teams))
        
        expected_shape = [2, 2, 2, 2, 2, 2, 2, 2]
        self.assertEqual(shape, expected_shape)

    def test_calculate_bracket_shape_without_byes_large_bracket(self):
        teams = list(range(1, 1025))

        generator = BracketGenerator(self.teams)
        shape = generator.calculate_bracket_shape(len(teams))
        
        expected_shape = [2] * 512
        self.assertEqual(shape, expected_shape)

    def test_calculate_bracket_shape_with_byes_one_match(self):
        teams = list(range(1, 10))

        generator = BracketGenerator(self.teams)
        shape = generator.calculate_bracket_shape(len(teams))
        
        expected_shape = [1, 1, 1, 1, 1, 1, 1, 2]
        self.assertEqual(shape, expected_shape)

    def test_calculate_bracket_shape_with_byes_no_byes_equals_no_matches(self):
        teams = list(range(1, 13))

        generator = BracketGenerator(self.teams)
        shape = generator.calculate_bracket_shape(len(teams))
        
        expected_shape = [1, 2, 1, 2, 1, 2, 1, 2]
        self.assertEqual(shape, expected_shape)

    def test_calculate_bracket_shape_with_byes_one_bye(self):
        teams = list(range(1, 16))

        generator = BracketGenerator(self.teams)
        shape = generator.calculate_bracket_shape(len(teams))
        
        expected_shape = [1, 2, 2, 2, 2, 2, 2, 2]
        self.assertEqual(shape, expected_shape)

    def test_calculate_bracket_shape_with_byes_large_bracket(self):
        teams = list(range(1, 80))

        generator = BracketGenerator(self.teams)
        shape = generator.calculate_bracket_shape(len(teams))
        
        expected_shape = [
            1, 1, 1, 1, 1, 1, 1, 2, 
            1, 1, 1, 2, 1, 1, 1, 2, 
            1, 1, 1, 2, 1, 1, 1, 2, 
            1, 1, 1, 2, 1, 1, 1, 2, 
            1, 1, 1, 2, 1, 1, 1, 2, 
            1, 1, 1, 2, 1, 1, 1, 2, 
            1, 1, 1, 2, 1, 1, 1, 2, 
            1, 1, 1, 2, 1, 1, 1, 2, 
            ]
        self.assertEqual(shape, expected_shape)



if __name__ == '__main__':
    unittest.main()