from collections import defaultdict

# ===========================
# TEAM CONFIGURATION - Edit this section to set restrictions
# ===========================
# Each team: (label, category, balls, can_pick_1, can_pick_top5)
#
#   can_pick_1  = False -> team won #1 last year, ineligible to pick #1 this year
#   can_pick_top5 = False -> team had top-5 picks two straight years, ineligible to pick top-5 this year
#

teams = [
    # --- Bottom 3 (2 balls each, protected: can't fall past 12) ---
    ("Bottom3-A", "Bottom 3", 2, True, True),
    ("Bottom3-B", "Bottom 3", 2, True, True),
    ("Bottom3-C", "Bottom 3", 2, True, True),
    # --- Other non-Play-In teams (3 balls each) ---
    ("Other-1", "Other non-PI", 3, True, True),
    ("Other-2", "Other non-PI", 3, True, True),
    ("Other-3", "Other non-PI", 3, True, True),
    ("Other-4", "Other non-PI", 3, True, True),
    ("Other-5", "Other non-PI", 3, True, True),
    ("Other-6", "Other non-PI", 3, True, True),
    ("Other-7", "Other non-PI", 3, True, True),
    # --- 9-10 Play-In teams (2 balls each) --
    ("PlayIn-1", "Play-In 9-10", 2, True, True),
    ("PlayIn-2", "Play-In 9-10", 2, True, True),
    ("PlayIn-3", "Play-In 9-10", 2, True, True),
    ("PlayIn-4", "Play-In 9-10", 2, True, True),
    # --- 7-8 game losers (1 ball each) ---
    ("GameLoser-7", "7-8 Loser", 1, True, True),
    ("GameLoser-8", "7-8 Loser", 1, True, True),
]


class NBALottery:
    """NBA Draft Lottery simulator with ball protections and restrictions."""
    
    def __init__(self, teams_config):
        """Initialize lottery with team configuration.
        
        Args:
            teams_config: List of tuples (label, category, balls, can_pick_1, can_pick_top5)
        """
        self.teams = teams_config
        self.setup_teams()
        self.pick_prob = None
    
    def setup_teams(self):
        """Extract and organize team data from configuration.
        
        ===========================
        DERIVED DATA
        ===========================
        """
        self.num_teams = len(self.teams)
        assert self.num_teams == 16, "Expected 16 teams, found {}".format(self.num_teams)
        
        self.labels = [t[0] for t in self.teams]
        self.categories = [t[1] for t in self.teams]
        self.balls = [t[2] for t in self.teams]
        self.can_pick_1 = [t[3] for t in self.teams]
        self.can_pick_top5 = [t[4] for t in self.teams]
        self.is_bottom3 = [c == "Bottom 3" for c in self.categories]
        
        # bitwise mask with 1s for all teams (initial state: all teams remain)
        self.FULL_MASK = (1 << self.num_teams) - 1
    
    def remaining_set(self, mask):
        """Yield indices of teams still in the draft."""
        for i in range(self.num_teams):
            if mask & (1 << i):
                yield i
    
    def count_bottom3(self, mask):
        """Count how many Bottom 3 teams are still in the draft."""
        return sum(1 for i in self.remaining_set(mask) if self.is_bottom3[i])
    
    def calculate_probabilities(self):
        """Run the DP calculation to compute pick probabilities.
        
        ===========================
        EXACT DP - bitmasking over remaining teams
        ===========================
        State: (mask, pick_number) where:
          mask = bitmask of remaining teams (1 = still in draft, 0 = already picked)
          pick_number = 1-based index of the current pick (1 to 16)
        Value: probability of each team being picked at each pick number, given optimal choices by all teams
        """
        self.pick_prob = [[0.0] * self.num_teams for _ in range(self.num_teams)]
        
        prob = defaultdict(float)
        prob[self.FULL_MASK] = 1.0
        
        for p in range(self.num_teams):
            new_prob = defaultdict(float)
            
            for mask, p_mask in prob.items():
                #1. if probabilty lower than 1e18, skip (pruning)
                if p_mask < 1e-18:
                    continue
                
                #2. determine eligible teams for this pick (those with 1 in mask and meeting restrictions)
                b3_remaining = self.count_bottom3(mask)
                slots_left_in_top12 = 12 - p
                
                #3. bottom 3 protection: if bottom 3 remaining would exceed pick remaining top-12 slots, force pick from bottom 3
                eligible_teams = []
                if p < 12 and b3_remaining >= slots_left_in_top12:
                    eligible_teams = [i for i in self.remaining_set(mask) if self.is_bottom3[i]]
                else:
                    for i in self.remaining_set(mask):
                        if p == 0 and not self.can_pick_1[i]:
                            continue
                        if p < 5 and not self.can_pick_top5[i]:
                            continue
                        eligible_teams.append(i)
                
                #4. sum total eligible balls for this state
                total_balls = sum(self.balls[i] for i in eligible_teams)
                if total_balls == 0:
                    continue
                
                #5. for each eligible team
                for i in eligible_teams:
                    # 5a calculate probability of picking that team
                    pick_i_prob = self.balls[i] / total_balls

                    # 5b update pick_prob for this pick and team
                    self.pick_prob[p][i] += p_mask * pick_i_prob
                    
                    # 5c update new_prob for the next state (mask with that team removed, odds of reaching that state)
                    new_mask = mask ^ (1 << i)
                    new_prob[new_mask] += p_mask * pick_i_prob
            
            prob = new_prob
    
    def print_ball_pool(self):
        """Print ball pool breakdown by category."""
        print("=" * 80)
        print("BALL POOL BY CATEGORY")
        print("=" * 80)
        
        category_info = defaultdict(lambda: {"teams": [], "balls_per_team": 0})
        for i, category in enumerate(self.categories):
            category_info[category]["teams"].append(self.labels[i])
            category_info[category]["balls_per_team"] = self.balls[i]
        
        for category in category_info:
            print(f"{category:<20} {len(category_info[category]['teams']):>3} teams x {category_info[category]['balls_per_team']:>3} balls")
        print("-" * 80)
        print()
    
    def print_restrictions(self):
        """Print teams with pick restrictions."""
        print("=" * 80)
        print("TEAMS WITH PICK RESTRICTIONS")
        print("=" * 80)
        
        restricted_teams = []
        for i, label in enumerate(self.labels):
            restrictions = []
            if not self.can_pick_1[i]:
                restrictions.append("#1 ineligible")
            if not self.can_pick_top5[i]:
                restrictions.append("Top-5 ineligible")
            if restrictions:
                restricted_teams.append((label, ", ".join(restrictions)))
        
        if restricted_teams:
            for label, restrictions in restricted_teams:
                print(f"{label:<20} {restrictions}")
        else:
            print("No teams have restrictions")
        print()
    
    def print_probability_table(self):
        """Print probability table for each team and pick."""
        print("=" * 80)
        print("PROBABILITY TABLE: TEAM CHANCES FOR EACH PICK (1-16)")
        print("=" * 80)
        
        header = "Team                 Cat              "
        for pick in range(1, 17):
            header += f"{'#'+str(pick):>7}"
        print(header)
        print("-" * (len(header)))
        
        for i, label in enumerate(self.labels):
            row = f"{label:<20} {self.categories[i]:<17}"
            for p in range(self.num_teams):
                prob_pct = self.pick_prob[p][i] * 100
                row += f"{prob_pct:>6.2f}%"
            print(row)
        
        print()
        print("=" * 80)
    
    def run(self):
        """Run the lottery simulation and print results."""
        self.calculate_probabilities()
        self.print_ball_pool()
        self.print_restrictions()
        self.print_probability_table()


if __name__ == "__main__":
    lottery = NBALottery(teams)
    lottery.run()

