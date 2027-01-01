SEASON = "2627"                       # mã mùa của football-data.co.uk
HISTORY = ["2122", "2223", "2324", "2425", "2526"]
FD_URL = "https://www.football-data.co.uk/mmz4281/{season}/{div}.csv"
FPL = "https://fantasy.premierleague.com/api/"

# Tên trong FPL -> tên trong football-data
ALIASES = {"Man Utd": "Man United", "Spurs": "Tottenham"}

START_ELO = {"E0": 1500.0, "E1": 1350.0}
K = 20.0
HOME_ADV = 60.0
N_SIMS = 20000
RATING_NOISE = 45.0                   # độ bất định Elo trong mỗi mùa giả lập
POINT_DEDUCTIONS = {}                 # ví dụ {"Everton": 6}
