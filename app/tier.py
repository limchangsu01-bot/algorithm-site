"""BOJ/solved.ac style tier system.

Maps Codeforces-style numeric ratings to Bronze5 ~ Ruby1 tiers
with colors matching solved.ac.
"""
from __future__ import annotations

TIERS = [
    # (min_rating, tier_name, tier_short, color_bg, color_text, emoji)
    (0,    "Bronze 5",   "B5", "#ad5600", "#fff", "🥉"),
    (850,  "Bronze 4",   "B4", "#ad5600", "#fff", "🥉"),
    (900,  "Bronze 3",   "B3", "#ad5600", "#fff", "🥉"),
    (950,  "Bronze 2",   "B2", "#ad5600", "#fff", "🥉"),
    (1000, "Bronze 1",   "B1", "#ad5600", "#fff", "🥉"),
    (1050, "Silver 5",   "S5", "#435f7a", "#fff", "🥈"),
    (1100, "Silver 4",   "S4", "#435f7a", "#fff", "🥈"),
    (1150, "Silver 3",   "S3", "#435f7a", "#fff", "🥈"),
    (1200, "Silver 2",   "S2", "#435f7a", "#fff", "🥈"),
    (1250, "Silver 1",   "S1", "#435f7a", "#fff", "🥈"),
    (1300, "Gold 5",     "G5", "#ec9a00", "#fff", "🥇"),
    (1350, "Gold 4",     "G4", "#ec9a00", "#fff", "🥇"),
    (1400, "Gold 3",     "G3", "#ec9a00", "#fff", "🥇"),
    (1450, "Gold 2",     "G2", "#ec9a00", "#fff", "🥇"),
    (1500, "Gold 1",     "G1", "#ec9a00", "#fff", "🥇"),
    (1550, "Platinum 5", "P5", "#27e2a4", "#1a1a1a", "💎"),
    (1600, "Platinum 4", "P4", "#27e2a4", "#1a1a1a", "💎"),
    (1700, "Platinum 3", "P3", "#27e2a4", "#1a1a1a", "💎"),
    (1800, "Platinum 2", "P2", "#27e2a4", "#1a1a1a", "💎"),
    (1900, "Platinum 1", "P1", "#27e2a4", "#1a1a1a", "💎"),
    (2000, "Diamond 5",  "D5", "#00b4fc", "#fff", "💠"),
    (2100, "Diamond 4",  "D4", "#00b4fc", "#fff", "💠"),
    (2200, "Diamond 3",  "D3", "#00b4fc", "#fff", "💠"),
    (2300, "Diamond 2",  "D2", "#00b4fc", "#fff", "💠"),
    (2400, "Diamond 1",  "D1", "#00b4fc", "#fff", "💠"),
    (2500, "Ruby 5",     "R5", "#ff0062", "#fff", "❤️‍🔥"),
    (2600, "Ruby 4",     "R4", "#ff0062", "#fff", "❤️‍🔥"),
    (2700, "Ruby 3",     "R3", "#ff0062", "#fff", "❤️‍🔥"),
    (2800, "Ruby 2",     "R2", "#ff0062", "#fff", "❤️‍🔥"),
    (2900, "Ruby 1",     "R1", "#ff0062", "#fff", "❤️‍🔥"),
]


def rating_to_tier(rating: int) -> dict:
    """Convert numeric rating to tier info dict."""
    result = TIERS[0]
    for t in TIERS:
        if rating >= t[0]:
            result = t
        else:
            break
    return {
        "name": result[1],
        "short": result[2],
        "bg": result[3],
        "text": result[4],
        "emoji": result[5],
        "rating": rating,
    }
