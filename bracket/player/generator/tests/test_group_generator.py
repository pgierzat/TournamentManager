import unittest
from bracket.player.generator.group_generator import GroupGenerator
from bracket.player.generator.exceptions import NotEnoughTeamsToGenerateGroupsError, DuplicateTeamsIdsError

class TestGroupGenerator(unittest.TestCase):
    def setUp(self):
        self.teams = [1, 2, 3, 4, 5, 6, 7, 8]
        
    def test_init_with_valid_teams(self):
        generator = GroupGenerator(self.teams, 2)
        self.assertEqual(generator.no_teams, 8)
        self.assertEqual(generator.no_groups, 2)
        
    def test_init_with_duplicate_teams(self):
        teams = [1, 2, 2, 3, 4]
        with self.assertRaises(DuplicateTeamsIdsError):
            GroupGenerator(teams, 2)
            
    def test_init_with_not_enough_teams(self):
        teams = [1, 2, 3]
        with self.assertRaises(NotEnoughTeamsToGenerateGroupsError):
            GroupGenerator(teams, 2)
            
    def test_group_generation_equal_groups(self):
        generator = GroupGenerator(self.teams, 2)
        groups = generator.generate()
        
        # Check if we have correct number of groups
        self.assertEqual(len(groups), 2)
        
        # Check if all teams are used exactly once
        used_teams = []
        for group in groups:
            used_teams.extend(group)
        self.assertEqual(sorted(used_teams), sorted(self.teams))
        
        # Check if groups are roughly equal size
        group_sizes = [len(group) for group in groups]
        self.assertEqual(group_sizes, [4, 4])
    
    def test_group_generation_not_equal_groups(self):
        generator = GroupGenerator(self.teams, 3)
        groups = generator.generate()
        
        # Check if we have correct number of groups
        self.assertEqual(len(groups), 3)
        
        # Check if all teams are used exactly once
        used_teams = []
        for group in groups:
            used_teams.extend(group)
        self.assertEqual(sorted(used_teams), sorted(self.teams))
        
        # Check if groups are roughly equal size
        group_sizes = [len(group) for group in groups]
        self.assertEqual(group_sizes, [3, 3, 2])
        
    def test_calculate_group_sizes_equal_groups(self):
        generator = GroupGenerator(self.teams, 2)
        sizes = generator.calculate_group_sizes()
        
        self.assertEqual(sizes, [4, 4])
    
    def test_calculate_group_sizes_equal_groups_many_teams_in_group(self):
        teams = list(range(1, 257)) # List of 256 teams
        generator = GroupGenerator(teams, 2)
        sizes = generator.calculate_group_sizes()
        
        self.assertEqual(sizes, [128, 128])

    def test_calculate_group_sizes_equal_groups_many_groups(self):
        teams = list(range(1, 361)) # List of 360 teams
        generator = GroupGenerator(teams, 120)
        sizes = generator.calculate_group_sizes()
        
        expected_sizes = [3] * 120
        self.assertEqual(sizes, expected_sizes)

    def test_calculate_group_sizes_not_equal_groups(self):
        generator = GroupGenerator(self.teams, 3)
        sizes = generator.calculate_group_sizes()
        
        self.assertEqual(sizes, [3, 3, 2])

    def test_calculate_group_sizes_not_equal_groups_many_teams_in_group(self):
        teams = list(range(1, 259)) # List of 360 teams
        generator = GroupGenerator(teams, 5)
        sizes = generator.calculate_group_sizes()
        
        self.assertEqual(sizes, [52, 52, 52, 51, 51])

    def test_calculate_group_sizes_not_equal_groups_many_groups(self):
        teams = list(range(1, 201)) # List of 200 teams
        generator = GroupGenerator(teams, 30)
        sizes = generator.calculate_group_sizes()
        
        expected_sizes = [7] * 20 + [6] * 10
        self.assertEqual(sizes, expected_sizes)

        
if __name__ == '__main__':
    unittest.main()