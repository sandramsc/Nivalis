"""Inclusive, thoughtfully curated seasonal greetings."""

from itertools import product


OPENINGS = (
    "As the year draws to a close, we wanted to send " "some warm wishes your way.",
    "Whatever this year has looked like for you, "
    "we hope the coming days treat you well.",
    "A little seasonal greeting from our corner " "of the world to yours.",
    "Before another year comes to an end, "
    "we wanted to take a moment to wish you well.",
    "However you spend this time of year, "
    "we hope there is something enjoyable about it.",
    "Wherever in the world you happen to be, "
    "here is a small greeting from your community.",
    "A little hello from the Holiday Post Office " "as another year comes to a close.",
    "With the new year around the corner, " "we wanted to share some seasonal cheer.",
    "In the middle of everything going on this season, "
    "here is a small note just for you.",
    "It is that time of year again, and we wanted "
    "to send a little festive cheer your way.",
    "Whether these days are busy or quiet for you, " "we hope you get to enjoy them.",
    "From different corners of the world, " "we are sending our very best wishes.",
    "Everyone spends this time of year differently. "
    "We hope yours is enjoyable in its own way.",
    "Here is a little holiday mail to brighten " "an otherwise ordinary day.",
    "As we approach the end of another year, " "we have a few good wishes to share.",
    "No matter where you are reading this from, "
    "we wanted to send you a friendly seasonal greeting.",
)


WISHES = (
    "May the coming days bring good food, "
    "good conversations and plenty of reasons to laugh.",
    "We hope you get to spend some time doing " "whatever makes you happy.",
    "May the new year bring good health, "
    "new experiences and plenty of enjoyable moments.",
    "We hope you find some time to relax, "
    "enjoy your favourite things and take life "
    "at your own pace.",
    "May the months ahead bring interesting adventures, "
    "good company and a few pleasant surprises.",
    "We hope the year ahead gives you plenty " "to look forward to.",
    "May there be more laughter, enjoyable conversations "
    "and memorable moments in the coming year.",
    "We hope you discover something new that makes "
    "you smile, whether it is a place, a song "
    "or a favourite meal.",
    "May the days ahead be filled with simple pleasures "
    "and a little time to enjoy them.",
    "We hope the coming year brings opportunities "
    "to explore, try new things and make good memories.",
    "May you find enjoyment in familiar favourites "
    "and discover a few new ones along the way.",
    "We hope there are plenty of good days ahead, "
    "with room for both adventure and relaxation.",
    "May the coming months bring moments of happiness, " "kindness and good humour.",
    "We hope you get to enjoy the little things, "
    "from a favourite snack to a really good conversation.",
    "May the new year bring pleasant surprises, "
    "meaningful experiences and plenty of laughter.",
    "We hope the days ahead bring good health, "
    "peace of mind and something nice to look forward to.",
)


ENDINGS = (
    "Here's to a good year ahead.",
    "Enjoy the season in your own way.",
    "All the best for the coming year.",
    "Take care and enjoy the days ahead.",
    "Here's to more good moments and happy memories.",
    "We hope it's a good season for you.",
    "Whatever your plans, enjoy them!",
    "Here's to a fresh start and good times ahead.",
    "Sending our best wishes across the miles.",
    "Enjoy whatever this season brings your way.",
    "Here's to another year of good company " "and new experiences.",
    "We hope the new year gets off to a good start.",
    "Take good care of yourself.",
    "Here's to the small things that make life enjoyable.",
    "Whatever comes next, we hope it goes well for you.",
    "Until the new year, stay well and keep smiling.",
)


SIGNATURE = "Happy holidays,\nBlack Python Devs"


def generate_letters() -> list[str]:
    return ["\n\n".join(parts) for parts in product(OPENINGS, WISHES, ENDINGS)]
