from bracket.player.generator.exceptions import NotEnoughTeamsToGenerateBracketError
from bracket.player.generator.exceptions import DuplicateTeamsIdsError
from bracket.player.generator.exceptions import InvalidNumberOfSeedsError
import random
import math

class BracketGenerator():
    def __init__(self, teams):
        self.teams = teams
        self.no_teams = len(teams)
        
        if self.no_teams <= 2:
            raise NotEnoughTeamsToGenerateBracketError()
        
        unique_teams = set(teams)
        if len(teams) != len(unique_teams):
            raise DuplicateTeamsIdsError(
                "You cannot have two teams with same ID"
            )

    def generate(self, seeded=False, no_seeds=2):
        # Valid no_seeds is a power of 2, greater or equals 2.
        if seeded and (no_seeds & (no_seeds - 1) or no_seeds <= 1 or math.log2(self.no_teams) < 2):
            raise InvalidNumberOfSeedsError()
        
        bracket_shape = self.calculate_bracket_shape(self.no_teams)
        
        bracket = []

        if seeded:
            seeded_teams = self.teams[:no_seeds]
            not_seeded_teams = self.teams[no_seeds:]

            seeded_teams_to_draw = seeded_teams.copy()
            not_seeded_teams_to_draw = not_seeded_teams.copy()

            for num, size in enumerate(bracket_shape):
                if num % (len(bracket_shape) // no_seeds) == 0:
                    first_team = random.choice(seeded_teams_to_draw)
                    seeded_teams_to_draw.remove(first_team)
                else:
                    first_team = random.choice(not_seeded_teams_to_draw)
                    not_seeded_teams_to_draw.remove(first_team)
                
                match = [first_team]
                
                if size == 2:
                    second_team = random.choice(not_seeded_teams_to_draw)
                    not_seeded_teams_to_draw.remove(second_team)
                    match.append(second_team)

                bracket.append(match)

        else:    
            teams_to_draw = self.teams.copy()
            for size in bracket_shape:
                match = random.sample(teams_to_draw, size)
                bracket.append(match)
                for team in match:
                    teams_to_draw.remove(team)

        return bracket
    
    def calculate_bracket_shape(self, no_teams):
        full_bracket_height = math.ceil(math.log2(no_teams))
        full_bracket_no_teams = int(math.pow(2, full_bracket_height))
        full_bracket = [2] * (full_bracket_no_teams // 2)
          
        no_byes = full_bracket_no_teams - no_teams

        return self.find_byes(full_bracket, no_byes)
    
    def find_byes(self, bracket, no_byes):
        if no_byes == 0:
            return bracket
        
        bracket_size = len(bracket)
        
        if bracket_size == 1:
            return [1]
        
        left_bracket = bracket[:bracket_size//2]
        right_bracket = bracket[bracket_size//2:]

        right_byes = no_byes//2
        left_byes = no_byes - right_byes

        return self.find_byes(left_bracket, left_byes) + self.find_byes(right_bracket, right_byes)        

