import copy
import math
import random
import tkinter as tk
from tkinter import messagebox, simpledialog

# IMAGES
# Put the path to your folder of card images here.
IMAGE_FOLDER = r"C:\Users\coold\Computer Science\Unstable Unicorns\Unstable Unicorns Card Images"
IMAGE_EXTENSION = ".png"
CARD_BACK = IMAGE_FOLDER + "card_back" + IMAGE_EXTENSION


#players (stables)

p1 = []
p2 = []
p3 = []
p4 = []
p5 = []
p6 = []
p7 = []
p8 = []

#players (hands)

h1 = []
h2 = []
h3 = []
h4 = []
h5 = []
h6 = []
h7 = []
h8 = []

root = tk.Tk()
root.title("Unstable Unicorns")

#How many players are playing?
players = simpledialog.askinteger("Players", "How many players? (2-8)",
                                  minvalue=2, maxvalue=8, parent=root)
if players is None:
    root.destroy()
    raise SystemExit

stables = [p1, p2, p3, p4, p5, p6, p7, p8][:players]
hands = [h1, h2, h3, h4, h5, h6, h7, h8][:players]

WIN_UNICORNS = 7      # unicorns in your stable needed to win
START_HAND = 5
HAND_LIMIT = 7


#create cards and decks
# Every card is given a short image name (like "red"). The full path is built from
# IMAGE_FOLDER + type + "_" + name + IMAGE_EXTENSION, e.g. bby_red.png,
# so the card and its picture are linked together.

class Card:
    # Optional extras used by the newer cards. Every card type below inherits these,
    # so old cards simply leave them empty.
    tags = frozenset()     # passive effects the game looks for, e.g. "immune"
    enter_cond = None      # function(p) -> True if the card may enter p's stable
    begin = None           # function(card, p) - runs at the start of its owner's turn
    begin_any = None       # function(card, owner, turn_player) - runs at the start of EVERY turn
    leave = None           # function(owner) - runs when it is sacrificed or destroyed


class BabyCorns(Card):
    def __init__(self, type, name, amount, image):
        self.name = name
        self.type = type
        self.amount = amount
        self.ability = None
        self.image = IMAGE_FOLDER + "\\" + type + "_" + image + IMAGE_EXTENSION

class BasicCorns(Card):
    def __init__(self, type, name, amount, image):
        self.name = name
        self.type = type
        self.amount = amount
        self.ability = None
        self.image = IMAGE_FOLDER + "\\" + type + "_" + image + IMAGE_EXTENSION

class MagicCorns(Card):
    def __init__(self, type, name, amount, ability, image):
        self.name = name
        self.type = type
        self.amount = amount
        self.ability = ability
        self.image = IMAGE_FOLDER + "\\" + type + "_" + image + IMAGE_EXTENSION

class MagicSpell(Card):
    def __init__(self, type, name, amount, ability, image):
        self.name = name
        self.type = type
        self.amount = amount
        self.ability = ability
        self.image = IMAGE_FOLDER + "\\" + type + "_" + image + IMAGE_EXTENSION


class Interrupts(Card):
    def __init__(self, type, name, amount, ability, image):
        self.name = name
        self.type = type
        self.amount = amount
        self.ability = ability
        self.image = IMAGE_FOLDER + "\\" + type + "_" + image + IMAGE_EXTENSION


class Upgrades(Card):
    # ability is a text tag that the game checks for (see helper functions)
    def __init__(self, type, name, amount, ability, image):
        self.name = name
        self.type = type
        self.amount = amount
        self.ability = ability
        self.image = IMAGE_FOLDER + "\\" + type + "_" + image + IMAGE_EXTENSION


class Downgrades(Card):
    # ability is a text tag that the game checks for (see helper functions)
    def __init__(self, type, name, amount, ability, image):
        self.name = name
        self.type = type
        self.amount = amount
        self.ability = ability
        self.image = IMAGE_FOLDER + "\\" + type + "_" + image + IMAGE_EXTENSION


def extra(card, tags=(), cond=None, begin=None, begin_any=None, leave=None):
    # attaches the optional extras to a card and hands the card back
    card.tags = frozenset(tags)
    card.enter_cond = cond
    card.begin = begin
    card.begin_any = begin_any
    card.leave = leave
    return card


UNICORN_TYPES = ("bby", "bsc", "mgc")

def is_unicorn(card):
    return card.type in UNICORN_TYPES

def is_upgrade_or_downgrade(card):
    return card.type in ("upg", "dwn")


# GAME STATE
nursery = []
deck = []
discard_pile = []
current = 0          # whose turn it is (0 = player 1)
actions_left = 0
hidden = True        # hides the hand while passing the screen around
game_over = False
extra_turns = 0      # extra turns waiting to be taken (Time Warp)
skip_actions = False # set by cards that end your turn before the action phase
borrowed = []        # (original owner, card) pairs to give back at end of turn
playing_card = None  # the spell that is being played right now
spell_handled = False  # a spell sets this when it already put itself somewhere
entering = None      # the card whose "enters your stable" effect is running
open_win = None      # the window that shows open hands


# STABLE HELPERS (tags, entering, leaving)

def has_tag(p, tag):
    for c in stables[p]:
        if tag in c.tags:
            return True
    return False

def has_basic(p):
    for c in stables[p]:
        if c.type == "bsc":
            return True
    return False

def triggers_off(p):
    # Silence: triggered effects of unicorns in this stable don't trigger
    return has_tag(p, "no_triggers")

def can_enter(p, card):
    if card.enter_cond is not None and not card.enter_cond(p):
        return False
    if card.type == "bsc":
        # Queen Bee Unicorn: basics can't enter any stable except the owner's
        for owner in range(players):
            if owner != p and has_tag(owner, "no_basic_others"):
                return False
    return True

def churn(p):
    # Revolving Door: every time a unicorn enters or leaves, discard a card
    for c in stables[p][:]:
        if "churn" in c.tags:
            discard_from_hand(p, "Player " + str(p + 1) + " (Barbed Wire): discard a card")

def enter_stable(p, card, run_enter=True):
    # the one way a card gets into a stable; returns False if it isn't allowed in
    global entering
    if not can_enter(p, card):
        return False
    stables[p].append(card)
    if is_unicorn(card):
        churn(p)
    if run_enter and card.type == "mgc" and callable(card.ability) and not triggers_off(p):
        entering = card
        card.ability(p)
    return True

def take_out(owner, card):
    # removes a card from a stable (without deciding where it goes)
    stables[owner].remove(card)
    if is_unicorn(card):
        churn(owner)

def move_card(card, src, dst):
    # moves a card between stables, never loses it
    if not can_enter(dst, card):
        messagebox.showinfo("Can't move", card.name + " can't enter Player " + str(dst + 1) +
                            "'s stable.", parent=root)
        return False
    take_out(src, card)
    enter_stable(dst, card, False)
    return True

def return_to_hand(owner, card):
    take_out(owner, card)
    if card.type == "bby":
        nursery.append(card)      # babies always go home to the nursery
    else:
        hands[owner].append(card)

def send_away(owner, card, how="destroy"):
    # how = "destroy", "sacrifice" or "discard". Returns True if the card left.
    if card not in stables[owner]:
        return False
    if how == "destroy":
        if "immune" in card.tags:
            messagebox.showinfo("Immune", card.name + " can't be destroyed.", parent=root)
            return False
        if is_unicorn(card):
            for g in stables[owner]:
                if g is not card and "guardian" in g.tags:
                    if ask_yes("Player " + str(owner + 1) + " - " + g.name,
                               card.name + " is about to be destroyed.\nSacrifice " +
                               g.name + " instead?"):
                        return send_away(owner, g, "sacrifice")
    take_out(owner, card)
    if how != "discard" and "bounce" in card.tags:
        hands[owner].append(card)             # returns to hand instead
    elif (how != "discard" and "undying" in card.tags and len(hands[owner]) > 0
          and enter_stable(owner, card)):
        return True                           # came straight back into the stable
    elif card.type == "bby":
        nursery.append(card)
    else:
        discard_pile.append(card)
    if how != "discard" and card.leave is not None and is_unicorn(card) and not triggers_off(owner):
        card.leave(owner)
    return True


# CARD ABILITIES (each one gets the number of the player using it)

def draw_card(p):
    global deck, discard_pile
    if len(deck) == 0 and len(discard_pile) > 0:
        deck = discard_pile[:]
        discard_pile.clear()
        random.shuffle(deck)
    if len(deck) > 0:
        hands[p].append(deck.pop())

def discard_from_hand(p, prompt):
    if len(hands[p]) == 0:
        return
    i = choose_card(prompt, hands[p])
    discard_pile.append(hands[p].pop(i))

def discard_matching(p, prompt, test):
    # discard a card from your hand that passes the test; False if you couldn't
    options = [c for c in hands[p] if test(c)]
    if len(options) == 0:
        return False
    c = options[choose_card(prompt, options)]
    hands[p].remove(c)
    discard_pile.append(c)
    return True

def reshuffle_discard():
    deck.extend(discard_pile)
    discard_pile.clear()
    random.shuffle(deck)

def protected(owner):
    # an upgrade with the "shield" tag protects the whole stable
    for c in stables[owner]:
        if c.ability == "shield":
            return True
    return False

def enemy_unicorns(p):
    found = []
    for owner in range(players):
        if owner != p and not protected(owner):
            for c in stables[owner]:
                if is_unicorn(c) and "immune" not in c.tags:
                    found.append((owner, c))
    return found

def find_cards(p, who="any", test=None, harm=False):
    # list of (owner, card) pairs. who = "any", "own" or "enemy".
    found = []
    for owner in range(players):
        if who == "own" and owner != p:
            continue
        if who == "enemy" and owner == p:
            continue
        if owner != p and protected(owner):
            continue
        for c in stables[owner]:
            if test is not None and not test(c):
                continue
            if harm and "immune" in c.tags:
                continue
            found.append((owner, c))
    return found

def pick_target(title, found):
    # makes the player click one of the (owner, card) pairs; None if the list is empty
    if len(found) == 0:
        messagebox.showinfo(title, "Nothing to choose.", parent=root)
        return None
    i = choose_card(title, [t[1] for t in found],
                    ["Player " + str(t[0] + 1) for t in found])
    return found[i]

def choose_player(title, exclude=None):
    others = [q for q in range(players) if q != exclude]
    k = choose_card(title, [stables_label_card(q) for q in others],
                    ["Player " + str(q + 1) for q in others])
    return others[k]

def sacrifice_own(p, prompt, test=None):
    t = pick_target(prompt, find_cards(p, "own", test))
    if t is None:
        return False
    return send_away(t[0], t[1], "sacrifice")

def destroy_card(p, prompt, test=None):
    t = pick_target(prompt, find_cards(p, "any", test, harm=True))
    if t is None:
        return False
    return send_away(t[0], t[1], "destroy")

def take_from_discard(title, test):
    # choose a card out of the discard pile; returns it (already removed) or None
    options = [c for c in discard_pile if test(c)]
    if len(options) == 0:
        messagebox.showinfo(title, "Nothing to take from the discard pile.", parent=root)
        return None
    card = options[choose_card(title, options)]
    discard_pile.remove(card)
    return card

def search_deck(p, title, test):
    # look through the deck for a card, add it to your hand, shuffle the deck
    options = [c for c in deck if test(c)]
    if len(options) == 0:
        messagebox.showinfo(title, "No matching card in the deck.", parent=root)
    else:
        card = options[choose_card(title, options)]
        deck.remove(card)
        hands[p].append(card)
    random.shuffle(deck)

def bounce_from(q, p, title):
    # return a card from q's stable to q's hand (player p is the one choosing)
    if q != p and protected(q):
        messagebox.showinfo(title, "Player " + str(q + 1) + "'s stable is protected.", parent=root)
        return False
    t = pick_target(title, [(q, c) for c in stables[q] if "immune" not in c.tags])
    if t is None:
        return False
    return_to_hand(q, t[1])
    return True


#original cards

def rhinocorn(p):
    # destroy a unicorn in another stable
    targets = enemy_unicorns(p)
    if len(targets) == 0:
        messagebox.showinfo("Rhinocorn", "No unicorns can be destroyed.")
        return
    i = choose_card("Rhinocorn: destroy which unicorn?",
                    [t[1] for t in targets],
                    ["Player " + str(t[0] + 1) for t in targets])
    send_away(targets[i][0], targets[i][1])

def llamacorn(p):
    # draw 2 cards, then discard 1
    draw_card(p)
    draw_card(p)
    discard_from_hand(p, "Llamacorn: discard a card")

def unicorn_wizard(p):
    # take a card from the discard pile back into your hand
    if len(discard_pile) == 0:
        messagebox.showinfo("Unicorn Wizard", "The discard pile is empty.")
        return
    i = choose_card("Unicorn Wizard: take which card?", discard_pile)
    hands[p].append(discard_pile.pop(i))

def card_surge(p):
    draw_card(p)
    draw_card(p)

def borrow(p):
    # steal a unicorn from another stable
    targets = enemy_unicorns(p)
    if len(targets) == 0:
        messagebox.showinfo("Borrow", "No unicorns can be taken.")
        return
    i = choose_card("Borrow: take which unicorn?",
                    [t[1] for t in targets],
                    ["Player " + str(t[0] + 1) for t in targets])
    move_card(targets[i][1], targets[i][0], p)

def second_chance(p):
    # put a unicorn from the discard pile into your stable
    options = [c for c in discard_pile if is_unicorn(c) and can_enter(p, c)]
    if len(options) == 0:
        messagebox.showinfo("Second Chance", "No unicorns in the discard pile.")
        return
    i = choose_card("Second Chance: revive which unicorn?", options)
    card = options[i]
    discard_pile.remove(card)
    enter_stable(p, card)


#NEW SPELLS

def time_warp(p):
    # draw 2, discard 3, then take another turn
    global extra_turns
    draw_card(p)
    draw_card(p)
    for i in range(3):
        discard_from_hand(p, "Change of Luck: discard a card (" + str(3 - i) + " left)")
    extra_turns += 1

def unicorn_poison(p):
    destroy_card(p, "Unicorn Poison: destroy which unicorn?", is_unicorn)

def unicorn_swap(p):
    # give one of your unicorns to a player, then steal a unicorn from that stable
    mine = [(p, c) for c in stables[p] if is_unicorn(c) and "immune" not in c.tags]
    others = sorted(set(o for o, c in enemy_unicorns(p)))
    if len(mine) == 0 or len(others) == 0:
        messagebox.showinfo("Unicorn Swap", "There is nothing to swap.", parent=root)
        return
    t = pick_target("Unicorn Swap: give away which unicorn?", mine)
    k = choose_card("Unicorn Swap: swap with whom?",
                    [stables_label_card(q) for q in others],
                    ["Player " + str(q + 1) for q in others])
    q = others[k]
    if not move_card(t[1], p, q):
        return
    options = [(q, c) for c in stables[q]
               if is_unicorn(c) and c is not t[1] and "immune" not in c.tags]
    s = pick_target("Unicorn Swap: steal which unicorn?", options)
    if s is not None:
        move_card(s[1], q, p)

def shake_up(p):
    # everyone discards a card, then the discard pile is shuffled into the deck
    for step in range(players):
        q = (p + step) % players
        discard_from_hand(q, "Player " + str(q + 1) + " (Mystical Vortex): discard a card")
    reshuffle_discard()

def bounce_back(p):
    # choose a player, return a card from their stable to their hand, they discard a card
    q = choose_player("Back Kick: choose a player")
    if bounce_from(q, p, "Back Kick: return which card?"):
        discard_from_hand(q, "Player " + str(q + 1) + " (Back Kick): discard a card")

def mass_recall(p):
    # return a card in each player's stable to their hand
    for q in range(players):
        if len(stables[q]) > 0:
            bounce_from(q, p, "Glitter Tornado: return which of Player " + str(q + 1) + "'s cards?")

def hand_swap(p):
    q = choose_player("Unfair Bargain: trade hands with whom?", exclude=p)
    mine = hands[p][:]
    hands[p][:] = hands[q]
    hands[q][:] = mine

def peek_and_steal(p):
    q = choose_player("Look at whose hand?", exclude=p)
    if len(hands[q]) == 0:
        messagebox.showinfo("Peek", "Player " + str(q + 1) + " has no cards.", parent=root)
        return
    i = choose_card("Player " + str(q + 1) + "'s hand - steal which card?", hands[q])
    hands[p].append(hands[q].pop(i))

def baby_plague(p):
    # all of a player's unicorns are discarded, they get the same number of babies
    q = choose_player("Unicorn Shrink Ray: choose a player")
    if q != p and protected(q):
        messagebox.showinfo("Unicorn Shrink Ray", "That stable is protected.", parent=root)
        return
    gone = [c for c in stables[q] if is_unicorn(c) and "immune" not in c.tags]
    for c in gone:
        send_away(q, c, "discard")
    for n in range(len(gone)):
        if len(nursery) == 0:
            break
        i = choose_card("Unicorn Shrink Ray: baby for Player " + str(q + 1), nursery)
        enter_stable(q, nursery.pop(i))

def dark_ritual(p):
    # sacrifice a card, then destroy 2 cards
    if not sacrifice_own(p, "Two-For-One: sacrifice which of your cards?"):
        return
    for i in range(2):
        destroy_card(p, "Two-For-One: destroy a card (" + str(2 - i) + " left)")

def clean_slate(p):
    # every upgrade and downgrade is sacrificed, then discard pile goes into the deck
    for owner in range(players):
        for c in stables[owner][:]:
            if is_upgrade_or_downgrade(c):
                send_away(owner, c, "sacrifice")
    reshuffle_discard()

def total_reset(p):
    # shuffle this card, your hand and the discard pile into the deck, draw 5
    global spell_handled
    deck.append(playing_card)
    deck.extend(hands[p])
    hands[p].clear()
    deck.extend(discard_pile)
    discard_pile.clear()
    random.shuffle(deck)
    spell_handled = True
    for i in range(5):
        draw_card(p)

def deep_draw(p):
    draw_card(p)
    draw_card(p)
    draw_card(p)
    discard_from_hand(p, "Good Deals: discard a card")

def disenchant(p):
    # destroy an upgrade or downgrade
    destroy_card(p, "Targeted Destruction: which upgrade/downgrade?", is_upgrade_or_downgrade)

def rearrange(p):
    # move an upgrade or downgrade from any stable to another stable
    found = [(o, c) for o in range(players) for c in stables[o] if is_upgrade_or_downgrade(c)]
    t = pick_target("Re-Target: move which card?", found)
    if t is None:
        return
    q = choose_player("Re-Target: move it to whom?", exclude=t[0])
    move_card(t[1], t[0], q)


#NEW MAGIC UNICORNS (enter effects get p, begin effects get card and p)

def nursery_keeper_begin(card, p):
    if len(hands[p]) == 0 or len(nursery) == 0:
        return
    if ask_yes("Player " + str(p + 1) + " - " + card.name,
               "Discard a card to bring a baby unicorn from the nursery to your hand?"):
        discard_from_hand(p, card.name + ": discard a card")
        i = choose_card(card.name + ": take which baby?", nursery)
        hands[p].append(nursery.pop(i))

def phoenix_enter(p):
    draw_card(p)

def summoner_enter(p):
    options = [c for c in hands[p] if is_unicorn(c) and can_enter(p, c)]
    if len(options) == 0:
        return
    card = options[choose_card("Summoner: bring which unicorn into your stable?", options)]
    hands[p].remove(card)
    enter_stable(p, card)

def pickpocket_enter(p):
    q = choose_player("Pickpocket: take a random card from whom?", exclude=p)
    if len(hands[q]) > 0:
        c = random.choice(hands[q])
        hands[q].remove(c)
        hands[p].append(c)

def basic_friend_begin(card, p):
    options = [c for c in hands[p] if c.type == "bsc" and can_enter(p, c)]
    if len(options) == 0:
        return
    if ask_yes("Player " + str(p + 1) + " - " + card.name,
               "Bring a basic unicorn from your hand to your stable?"):
        c = options[choose_card(card.name + ": bring which basic unicorn?", options)]
        hands[p].remove(c)
        enter_stable(p, c)

def neigh_collector_enter(p):
    c = take_from_discard("Take which instant?", lambda c: c.type == "int")
    if c is not None:
        hands[p].append(c)

def gloomfinder_enter(p):
    if ask_yes("Gloomfinder Unicorn", "Search the deck for a downgrade card?"):
        search_deck(p, "Take which downgrade?", lambda c: c.type == "dwn")

def purifier_enter(p):
    for owner in range(players):
        for c in stables[owner][:]:
            if c.type == "dwn":
                send_away(owner, c, "destroy")

def wandering_begin_any(card, owner, turn_player):
    # at the start of every turn this unicorn walks to that player's stable
    if owner != turn_player and can_enter(turn_player, card):
        move_card(card, owner, turn_player)

def upgrade_thief_enter(p):
    found = find_cards(p, "enemy", lambda c: c.type == "upg")
    if len(found) == 0:
        return
    if ask_yes("Alluring Narwhal", "Steal an upgrade card?"):
        t = pick_target("Steal which upgrade?", found)
        if t is not None:
            move_card(t[1], t[0], p)

def reincarnation_begin(card, p):
    if ask_yes("Player " + str(p + 1) + " - " + card.name,
               "Sacrifice " + card.name + " to bring back a unicorn from the discard pile?"):
        if send_away(p, card, "sacrifice"):
            c = take_from_discard("Revive which unicorn?", lambda c: is_unicorn(c) and can_enter(p, c))
            if c is not None:
                enter_stable(p, c)

def undying_enter(p):
    discard_from_hand(p, "Unicorn Phoenix: discard a card")

def upgrade_seeker_enter(p):
    search_deck(p, "Take which upgrade?", lambda c: c.type == "upg")

def hex_enter(p):
    if ask_yes("Hex Unicorn", "Make a player discard a card?"):
        q = choose_player("Hex: which player discards?", exclude=p)
        discard_from_hand(q, "Player " + str(q + 1) + " (Hex): discard a card")

def cleaner_enter(p):
    if ask_yes("Chainsaw Unicorn", "Destroy an upgrade or downgrade card?"):
        disenchant(p)

def spell_collector_enter(p):
    if ask_yes("Magical Flying Unicorn", "Take a magic card from the discard pile?"):
        c = take_from_discard("Take which magic card?", lambda c: c.type == "spl")
        if c is not None:
            hands[p].append(c)

def kamikaze_enter(p):
    me = entering
    if me in stables[p] and ask_yes("Kamikaze Unicorn",
                                    "Sacrifice it to destroy a unicorn?"):
        if send_away(p, me, "sacrifice"):
            destroy_card(p, "Kamikaze: destroy which unicorn?", is_unicorn)

def boomerang_enter(p):
    q = choose_player("Mermaid Unicorn: choose a player")
    bounce_from(q, p, "Mermaid Unicorn: return which card?")

def vengeful_leave(owner):
    if ask_yes("Stabby the Unicorn", "Player " + str(owner + 1) + ": destroy a unicorn?"):
        destroy_card(owner, "Stabby the Unicorn: destroy which unicorn?", is_unicorn)

def doom_enter(p):
    # each player must sacrifice a unicorn
    for step in range(players):
        q = (p + step) % players
        sacrifice_own(q, "Player " + str(q + 1) + " (Doom): sacrifice a unicorn", is_unicorn)

def sea_seeker_enter(p):
    search_deck(p, "Take which narwhal card?", lambda c: "narwhal" in c.name.lower())

def graveyard_enter(p):
    c = take_from_discard("Take which unicorn?", is_unicorn)
    if c is not None:
        hands[p].append(c)


#NEW UPGRADE / DOWNGRADE START-OF-TURN EFFECTS

def necromancy_begin(card, p):
    # discard 2 unicorns from your hand to revive one from the discard pile
    if len([c for c in hands[p] if is_unicorn(c)]) < 2:
        return
    if ask_yes("Player " + str(p + 1) + " - " + card.name,
               "Discard 2 unicorn cards to bring a unicorn from the discard pile into your stable?"):
        for n in (1, 2):
            discard_matching(p, card.name + ": discard unicorn " + str(n) + " of 2", is_unicorn)
        c = take_from_discard("Revive which unicorn?", lambda c: is_unicorn(c) and can_enter(p, c))
        if c is not None:
            enter_stable(p, c)

def sacrificial_altar_begin(card, p):
    if ask_yes("Player " + str(p + 1) + " - " + card.name, "Sacrifice a card to destroy a card?"):
        if sacrifice_own(p, card.name + ": sacrifice which of your cards?"):
            destroy_card(p, card.name + ": destroy which card?")

def lease_begin(card, p):
    found = find_cards(p, "enemy", is_unicorn)
    if len(found) == 0:
        return
    if ask_yes("Player " + str(p + 1) + " - " + card.name,
               "Steal a unicorn until the end of your turn?"):
        t = pick_target(card.name + ": steal which unicorn?", found)
        if t is not None and move_card(t[1], t[0], p):
            borrowed.append((t[0], t[1]))

def blood_pact_begin(card, p):
    if sacrifice_own(p, card.name + ": sacrifice a unicorn", is_unicorn):
        draw_card(p)

def recycle_begin(card, p):
    global skip_actions
    if len([c for c in hands[p] if is_unicorn(c)]) == 0:
        return
    if ask_yes("Player " + str(p + 1) + " - " + card.name,
               "Discard a unicorn to take one from the discard pile into your hand? "
               "(This ends your turn.)"):
        discard_matching(p, card.name + ": discard a unicorn", is_unicorn)
        c = take_from_discard("Take which unicorn?", is_unicorn)
        if c is not None:
            hands[p].append(c)
        skip_actions = True


# CARDS THAT WOULD DO NOTHING CAN'T BE PLAYED
# Each check gets (player, the card being played) and returns True when playing the
# card right now would change nothing. Only spells are checked: a unicorn, upgrade or
# downgrade always changes something (it joins a stable). The checks are keyed by the
# spell's ability function, so renaming a card doesn't break them.

def hand_size(q, card):
    # cards in q's hand, not counting the card that is being played
    return len([c for c in hands[q] if c is not card])

def deck_has_cards():
    return len(deck) + len(discard_pile) > 0

def anyone_has_card(p):
    # True if your stable, or an unprotected stable, holds a card a spell could affect
    for q in range(players):
        if q == p or not protected(q):
            for c in stables[q]:
                if "immune" not in c.tags:
                    return True
    return False

def any_up_or_downgrade():
    for s in stables:
        for c in s:
            if is_upgrade_or_downgrade(c):
                return True
    return False

NO_EFFECT = {
    card_surge: lambda p, card: not deck_has_cards(),
    borrow: lambda p, card: not any(can_enter(p, c) for o, c in enemy_unicorns(p)),
    second_chance: lambda p, card: not any(is_unicorn(c) and can_enter(p, c) for c in discard_pile),
    unicorn_poison: lambda p, card: len(find_cards(p, "any", is_unicorn, harm=True)) == 0,
    unicorn_swap: lambda p, card: (not any(is_unicorn(c) and "immune" not in c.tags for c in stables[p])
                                   or len(enemy_unicorns(p)) == 0),
    shake_up: lambda p, card: (sum(hand_size(q, card) for q in range(players)) == 0
                               and len(discard_pile) == 0),
    bounce_back: lambda p, card: not anyone_has_card(p),
    mass_recall: lambda p, card: not anyone_has_card(p),
    hand_swap: lambda p, card: (hand_size(p, card) == 0
                                and all(len(hands[q]) == 0 for q in range(players) if q != p)),
    peek_and_steal: lambda p, card: all(len(hands[q]) == 0 for q in range(players) if q != p),
    baby_plague: lambda p, card: not any(
        (q == p or not protected(q)) and any(is_unicorn(c) and "immune" not in c.tags for c in stables[q])
        for q in range(players)),
    dark_ritual: lambda p, card: len(stables[p]) == 0,
    clean_slate: lambda p, card: not any_up_or_downgrade() and len(discard_pile) == 0,
    deep_draw: lambda p, card: not deck_has_cards() and hand_size(p, card) == 0,
    disenchant: lambda p, card: len(find_cards(p, "any", is_upgrade_or_downgrade, harm=True)) == 0,
    rearrange: lambda p, card: not any_up_or_downgrade(),
}

def would_do_nothing(p, card):
    if card.type != "spl":
        return False
    check = NO_EFFECT.get(card.ability)
    return check is not None and check(p, card)


# THE CARDS

#nursery cards
red = BabyCorns("bby", "Red Baby Unicorn", 1, "red")
pink = BabyCorns("bby", "Pink Baby Unicorn", 1, "pink")
orange = BabyCorns("bby", "Orange Baby Unicorn", 1, "orange")
yellow = BabyCorns("bby", "Yellow Baby Unicorn", 1, "yellow")
green = BabyCorns("bby", "Green Baby Unicorn", 1, "green")
blue = BabyCorns("bby", "Blue Baby Unicorn", 1, "blue")
purple = BabyCorns("bby", "Purple Baby Unicorn", 1, "purple")
black = BabyCorns("bby", "Black Baby Unicorn", 1, "black")
white = BabyCorns("bby", "White Baby Unicorn", 1, "white")
brown = BabyCorns("bby", "Brown Baby Unicorn", 1, "brown")
rainbow = BabyCorns("bby", "Rainbow Baby Unicorn", 1, "rainbow")
death = BabyCorns("bby", "Death Baby Unicorn", 1, "death")
narwhal = BabyCorns("bby", "Baby Narwhal", 1, "narwhal")

nursery_templates = [red, pink, orange, yellow, green, blue, purple,
                     black, white, brown, rainbow, death, narwhal]


#main deck

#basics
Red = BasicCorns("bsc", "Red Unicorn", 3, "red")
Orange = BasicCorns("bsc", "Orange Unicorn", 3, "orange")
Yellow = BasicCorns("bsc", "Yellow Unicorn", 3, "yellow")
Green = BasicCorns("bsc", "Green Unicorn", 3, "green")
Blue = BasicCorns("bsc", "Blue Unicorn", 3, "blue")
Indigo = BasicCorns("bsc", "Indigo Unicorn", 3, "indigo")
Purple = BasicCorns("bsc", "Purple Unicorn", 3, "purple")
Narwhal = BasicCorns("bsc", "Narwhal", 3, "narwhal")


#magics
Rhinocorn = MagicCorns("mgc", "Rhinocorn", 1, rhinocorn, "rhinocorn")
Llamacorn = MagicCorns("mgc", "Llamacorn", 2, llamacorn, "llamacorn")
UnicornWizard = MagicCorns("mgc", "Unicorn Wizard", 2, unicorn_wizard, "unicornwizard")

#new magics (the extra() part adds start-of-turn effects, tags and other rules)
NurseryKeeper = extra(MagicCorns("mgc", "Extremely Fertile Unicorn", 1, None, "extremelyfertileunicorn"),
                      begin=nursery_keeper_begin)
GuardianUnicorn = extra(MagicCorns("mgc", "Black Knight Unicorn", 1, None, "blackknightunicorn"),
                        tags=["guardian"])
PhoenixUnicorn = extra(MagicCorns("mgc", "Greedy Flying Unicorn", 1, phoenix_enter, "greedyflyingunicorn"),
                       tags=["bounce"])
SummonerUnicorn = MagicCorns("mgc", "Summoner Unicorn", 1, summoner_enter, "summoner")
PickpocketUnicorn = MagicCorns("mgc", "Pickpocket Unicorn", 1, pickpocket_enter, "pickpocket")
DoubleUnicorn = extra(MagicCorns("mgc", "Ginormous Unicorn", 1, None, "ginormousunicorn"),
                      tags=["counts2"])
BasicFriend = extra(MagicCorns("mgc", "Rainbow Unicorn", 1, None, "rainbowunicorn"),
                    cond=has_basic, begin=basic_friend_begin)
NeighCollector = extra(MagicCorns("mgc", "Neigh Collector Unicorn", 1, neigh_collector_enter, "neighcollector"),
                       tags=["bounce"])
Gloomfinder = MagicCorns("mgc", "Gloomfinder Unicorn", 1, gloomfinder_enter, "gloomfinder")
Purifier = MagicCorns("mgc", "Purifier Unicorn", 1, purifier_enter, "purifier")
WanderingUnicorn = extra(MagicCorns("mgc", "Puppicorn", 1, None, "puppicorn"),
                         begin_any=wandering_begin_any)
UpgradeThief = MagicCorns("mgc", "Alluring Narwhal", 1, upgrade_thief_enter, "alluringnarwhal")
Reincarnation = extra(MagicCorns("mgc", "Angel Unicorn", 1, None, "angelunicorn"),
                      begin=reincarnation_begin)
UndyingUnicorn = extra(MagicCorns("mgc", "Unicorn Phoenix", 1, undying_enter, "unicornphoenix"),
                       tags=["undying"])
UpgradeSeeker = MagicCorns("mgc", "Classy Narwhal", 1, upgrade_seeker_enter, "classynarwhal")
Unbreakable = extra(MagicCorns("mgc", "Magical Kittencorn", 1, None, "magicalkittencorn"),
                    tags=["immune"])
HexUnicorn = extra(MagicCorns("mgc", "Hex Unicorn", 1, hex_enter, "hex"),
                   tags=["bounce"])
CleanerUnicorn = MagicCorns("mgc", "Chainsaw Unicorn", 1, cleaner_enter, "chainsawunicorn")
SpellCollector = extra(MagicCorns("mgc", "Magical Flying Unicorn", 1, spell_collector_enter, "magicalflyingunicorn"),
                       tags=["bounce"])
Kamikaze = MagicCorns("mgc", "Kamikaze Unicorn", 1, kamikaze_enter, "kamikaze")
Boomerang = MagicCorns("mgc", "Mermaid Unicorn", 1, boomerang_enter, "mermaidunicorn")
Vengeful = extra(MagicCorns("mgc", "Stabby the Unicorn", 1, None, "stabbytheunicorn"),
                 leave=vengeful_leave)
Doom = MagicCorns("mgc", "Extremely Destructive Unicorn", 1, doom_enter, "extremelydestructiveunicorn")
SeaSeeker = MagicCorns("mgc", "Sea Seeker Unicorn", 1, sea_seeker_enter, "seaseeker")
Graveyard = extra(MagicCorns("mgc", "Graveyard Unicorn", 1, graveyard_enter, "graveyard"),
                  tags=["bounce"])

#spells
CardSurge = MagicSpell("spl", "Card Surge", 3, card_surge, "cardsurge")
Borrow = MagicSpell("spl", "Borrow", 2, borrow, "borrow")
SecondChance = MagicSpell("spl", "Second Chance", 2, second_chance, "secondchance")

#new spells
TimeWarp = MagicSpell("spl", "Change of Luck", 1, time_warp, "changeofluck")
UnicornPoison = MagicSpell("spl", "Unicorn Poison", 2, unicorn_poison, "unicornpoison")
UnicornSwap = MagicSpell("spl", "Unicorn Swap", 1, unicorn_swap, "unicornswap")
ShakeUp = MagicSpell("spl", "Mystical Vortex", 1, shake_up, "mysticalvortex")
BounceBack = MagicSpell("spl", "Back Kick", 1, bounce_back, "backkick")
MassRecall = MagicSpell("spl", "Glitter Tornado", 1, mass_recall, "glittertornado")
HandSwap = MagicSpell("spl", "Unfair Bargain", 1, hand_swap, "unfairbargain")
PeekAndSteal = MagicSpell("spl", "Blatant Thievery", 1, peek_and_steal, "blatantthievery")
BabyPlague = MagicSpell("spl", "Unicorn Shrink Ray", 1, baby_plague, "unicornshrinkray")
DarkRitual = MagicSpell("spl", "Two-For-One", 1, dark_ritual, "twoforone")
CleanSlate = MagicSpell("spl", "Reset Button", 1, clean_slate, "resetbutton")
TotalReset = MagicSpell("spl", "Shake Up", 1, total_reset, "shakeup")
DeepDraw = MagicSpell("spl", "Good Deals", 2, deep_draw, "gooddeals")
Disenchant = MagicSpell("spl", "Targeted Destruction", 2, disenchant, "targeteddestruction")
Rearrange = MagicSpell("spl", "Re-Target", 1, rearrange, "retarget")

#interrupts (play one on another player's turn to cancel the card they play)
Neigh = Interrupts("int", "Neigh", 6, None, "neigh")

#upgrades
RainbowAura = Upgrades("upg", "Rainbow Aura", 2, "shield", "rainbowaura")
DoubleDutch = Upgrades("upg", "Double Dutch", 2, "extra_draw", "doubledutch")

#new upgrades
BasicBarrier = extra(MagicCorns("mgc", "Queen Bee Unicorn", 1, None, "queenbeeunicorn"),
                     tags=["no_basic_others"])
NecromancyAltar = extra(Upgrades("upg", "Summoning Ritual", 1, None, "summoningritual"),
                        begin=necromancy_begin)
NeighWard = extra(Upgrades("upg", "Yay", 1, None, "yay"),
                  tags=["no_neigh"])
SacrificialAltar = extra(Upgrades("upg", "Glitter Bomb", 1, None, "glitterbomb"),
                         begin=sacrificial_altar_begin)
UnicornLease = extra(Upgrades("upg", "Unicorn Lasso", 1, None, "unicornlasso"),
                     begin=lease_begin)
BountifulHarvest = extra(Upgrades("upg", "Bountiful Harvest", 1, None, "bountifulharvest"),
                         tags=["draw2"], cond=has_basic)
DoubleTime = extra(Upgrades("upg", "Double Time", 1, None, "doubletime"),
                   tags=["extra_action"])
BloodPact = extra(Upgrades("upg", "Sadistic Ritual", 1, None, "sadisticritual"),
                  begin=blood_pact_begin)
RecycleAltar = extra(Upgrades("upg", "Recycle Altar", 1, None, "recyclealtar"),
                     begin=recycle_begin)

#downgrades
BlindingLight = Downgrades("dwn", "Blinding Light", 2, "blind", "blindinglight")
HeavyHooves = Downgrades("dwn", "Heavy Hooves", 2, "hand5", "heavyhooves")

#new downgrades
Muted = extra(Downgrades("dwn", "Muted", 1, None, "muted"), tags=["no_instants"])
RevolvingDoor = extra(Downgrades("dwn", "Barbed Wire", 1, None, "barbedwire"),
                      tags=["churn"])
Silence = extra(Downgrades("dwn", "Silence", 1, None, "silence"), tags=["no_triggers"])
Overcrowding = extra(Downgrades("dwn", "Tiny Stable", 1, None, "tinystable"),
                     tags=["overcrowd"])
OpenBook = extra(Downgrades("dwn", "Nanny Cam", 1, None, "nannycam"), tags=["open_hand"])
Stagnation = extra(Downgrades("dwn", "Broken Stable", 1, None, "brokenstable"),
                   tags=["no_upgrades"])

main_templates = [Red, Orange, Yellow, Green, Blue, Indigo, Purple, Narwhal,
                  Rhinocorn, Llamacorn, UnicornWizard,
                  NurseryKeeper, GuardianUnicorn, PhoenixUnicorn, SummonerUnicorn,
                  PickpocketUnicorn, DoubleUnicorn, BasicFriend, NeighCollector,
                  Gloomfinder, Purifier, WanderingUnicorn, UpgradeThief, Reincarnation,
                  UndyingUnicorn, UpgradeSeeker, Unbreakable, HexUnicorn, CleanerUnicorn,
                  SpellCollector, Kamikaze, Boomerang, Vengeful, Doom, SeaSeeker, Graveyard,
                  CardSurge, Borrow, SecondChance,
                  TimeWarp, UnicornPoison, UnicornSwap, ShakeUp, BounceBack, MassRecall,
                  HandSwap, PeekAndSteal, BabyPlague, DarkRitual, CleanSlate, TotalReset,
                  DeepDraw, Disenchant, Rearrange,
                  Neigh,
                  RainbowAura, DoubleDutch,
                  BasicBarrier, NecromancyAltar, NeighWard, SacrificialAltar, UnicornLease,
                  BountifulHarvest, DoubleTime, BloodPact, RecycleAltar,
                  BlindingLight, HeavyHooves,
                  Muted, RevolvingDoor, Silence, Overcrowding, OpenBook, Stagnation]


def build_pile(templates):
    pile = []
    for template in templates:
        for i in range(template.amount):
            pile.append(copy.copy(template))
    return pile


# GUI HELPERS
BIG = (144, 201)      # card size in your hand (1.5x the old 96x134)
SMALL = (93, 130)     # card size in stables (1.5x the old 62x87)
COLORS = {"bby": "#f8b4d9", "bsc": "#c9b8f5", "mgc": "#8fd3f4",
          "spl": "#ffd479", "int": "#ff8a80", "upg": "#a5e8a0", "dwn": "#b0b0b0"}

image_cache = {}   # keeps pictures alive (tkinter forgets them otherwise)


# CARD DESCRIPTIONS (shown in the bubble when you hover over a card in your hand)
# The key is the card's name, so if you rename a card, rename its key here too.
TYPE_LABELS = {"bby": "Baby Unicorn", "bsc": "Basic Unicorn", "mgc": "Magic Unicorn",
               "spl": "Spell", "int": "Instant", "upg": "Upgrade", "dwn": "Downgrade"}

DESCRIPTIONS = {
    # original cards
    "Rhinocorn": "When this enters your stable, destroy a unicorn in another player's stable.",
    "Llamacorn": "When this enters your stable, draw 2 cards, then discard 1.",
    "Unicorn Wizard": "When this enters your stable, take a card from the discard pile into your hand.",
    "Card Surge": "Draw 2 cards.",
    "Borrow": "Steal a unicorn from another player's stable.",
    "Second Chance": "Bring a unicorn from the discard pile into your stable.",
    "Neigh": "Play it on another player's turn to cancel the card they are playing.",
    "Rainbow Aura": "Other players can't target the cards in this stable.",
    "Double Dutch": "At the start of your turn, draw 1 extra card.",
    "Blinding Light": "Your unicorns don't count toward winning while this is in your stable.",
    "Heavy Hooves": "Your hand limit is 5 instead of 7.",
    # new magic unicorns
    "Extremely Fertile Unicorn": "At the start of your turn, you may discard a card to take a baby unicorn from the nursery into your hand.",
    "Black Knight Unicorn": "If another unicorn in your stable would be destroyed, you may sacrifice this card instead.",
    "Greedy Flying Unicorn": "When this enters your stable, draw a card. If it would be sacrificed or destroyed, return it to your hand instead.",
    "Summoner Unicorn": "When this enters your stable, bring a unicorn from your hand into your stable.",
    "Pickpocket Unicorn": "When this enters your stable, choose a player and take a random card from their hand.",
    "Ginormous Unicorn": "Counts as 2 unicorns when scoring.",
    "Rainbow Unicorn": "Can only enter if you have a basic unicorn in your stable. At the start of your turn, you may bring a basic unicorn from your hand into your stable.",
    "Neigh Collector Unicorn": "When this enters your stable, take an instant from the discard pile into your hand. If it would be sacrificed or destroyed, return it to your hand instead.",
    "Gloomfinder Unicorn": "When this enters your stable, you may search the deck for a downgrade and add it to your hand. Shuffle the deck.",
    "Purifier Unicorn": "When this enters your stable, destroy all downgrade cards.",
    "Puppicorn": "At the start of any player's turn, this unicorn moves to that player's stable.",
    "Alluring Narwhal": "When this enters your stable, you may steal an upgrade card.",
    "Angel Unicorn": "At the start of your turn, you may sacrifice this card to bring a unicorn from the discard pile into your stable.",
    "Unicorn Phoenix": "When this enters your stable, discard a card. If it is sacrificed or destroyed, it comes back to your stable if you have at least 1 card in your hand.",
    "Classy Narwhal": "When this enters your stable, search the deck for an upgrade, add it to your hand, and shuffle the deck.",
    "Magical Kittencorn": "Can't be destroyed or affected by spells.",
    "Hex Unicorn": "When this enters your stable, you may make a player discard a card. If it would be sacrificed or destroyed, return it to your hand instead.",
    "Chainsaw Unicorn": "When this enters your stable, you may destroy an upgrade or downgrade card.",
    "Magical Flying Unicorn": "When this enters your stable, you may take a spell from the discard pile into your hand. If it would be sacrificed or destroyed, return it to your hand instead.",
    "Kamikaze Unicorn": "When this enters your stable, you may sacrifice it to destroy a unicorn.",
    "Mermaid Unicorn": "When this enters your stable, choose a player and return a card from their stable to their hand.",
    "Stabby the Unicorn": "If this is sacrificed or destroyed, you may destroy a unicorn.",
    "Extremely Destructive Unicorn": "When this enters your stable, every player must sacrifice a unicorn.",
    "Sea Seeker Unicorn": "When this enters your stable, search the deck for a card with 'narwhal' in its name, add it to your hand, and shuffle the deck.",
    "Graveyard Unicorn": "When this enters your stable, take a unicorn from the discard pile into your hand. If it would be sacrificed or destroyed, return it to your hand instead.",
    "Queen Bee Unicorn": "Basic unicorns can't enter any other player's stable.",
    # new spells
    "Change of Luck": "Draw 2 cards, discard 3, then take another turn.",
    "Unicorn Poison": "Destroy a unicorn.",
    "Unicorn Swap": "Give one of your unicorns to another player's stable, then steal a unicorn from that stable.",
    "Mystical Vortex": "Every player discards a card, then the discard pile is shuffled into the deck.",
    "Back Kick": "Choose a player. Return a card from their stable to their hand, then they discard a card.",
    "Glitter Tornado": "Return a card in each player's stable to its owner's hand.",
    "Unfair Bargain": "Trade hands with another player.",
    "Blatant Thievery": "Look at another player's hand and steal 1 card.",
    "Unicorn Shrink Ray": "Choose a player. All their unicorns go to the discard pile and they get the same number of baby unicorns from the nursery.",
    "Two-For-One": "Sacrifice a card, then destroy 2 cards.",
    "Reset Button": "Every player sacrifices all their upgrades and downgrades. Shuffle the discard pile into the deck.",
    "Shake Up": "Shuffle this card, your hand and the discard pile into the deck, then draw 5 cards.",
    "Good Deals": "Draw 3 cards, then discard 1.",
    "Targeted Destruction": "Destroy an upgrade or downgrade card.",
    "Re-Target": "Move an upgrade or downgrade card from any stable to another player's stable.",
    # new upgrades
    "Summoning Ritual": "At the start of your turn, you may discard 2 unicorns from your hand to bring a unicorn from the discard pile into your stable.",
    "Yay": "The owner of this stable can't have their cards neighed.",
    "Glitter Bomb": "At the start of your turn, you may sacrifice a card. If you do, destroy a card.",
    "Unicorn Lasso": "At the start of your turn, you may steal a unicorn from another player's stable. At the end of your turn, return it.",
    "Bountiful Harvest": "Can only enter a stable that has a basic unicorn. At the start of your turn, draw 2 cards instead of 1.",
    "Double Time": "At the start of your turn, you get 2 actions.",
    "Sadistic Ritual": "At the start of your turn, sacrifice a unicorn, then draw a card.",
    "Recycle Altar": "At the start of your turn, you may discard a unicorn to take a unicorn from the discard pile into your hand. Then your turn ends.",
    # new downgrades
    "Muted": "You can't play instants (Neigh).",
    "Barbed Wire": "Each time a unicorn enters or leaves this stable, discard a card.",
    "Silence": "Triggered effects of unicorns in this stable don't trigger.",
    "Tiny Stable": "If this stable has more than 5 unicorns, sacrifice a unicorn.",
    "Nanny Cam": "The owner's hand is visible to all players (shown in a separate window).",
    "Broken Stable": "You can't play upgrade cards.",
}

def describe(card):
    text = DESCRIPTIONS.get(card.name)
    if text is None:
        if card.type == "bby":
            text = "Counts as a unicorn. Goes back to the nursery when it leaves a stable."
        elif card.type == "bsc":
            text = "No effect. Counts as a unicorn."
        else:
            text = "No description yet."
    return card.name + " (" + TYPE_LABELS[card.type] + ")\n" + text

tip_win = None     # the little hover bubble

def hide_tip():
    global tip_win
    if tip_win is not None:
        tip_win.destroy()
        tip_win = None

def show_tip(event, card):
    global tip_win
    hide_tip()
    tip_win = tk.Toplevel(root)
    tip_win.wm_overrideredirect(True)          # no title bar, just the bubble
    tk.Label(tip_win, text=describe(card), justify="left", wraplength=280,
             bg="#fffbd0", fg="#222", relief="solid", bd=1, padx=8, pady=6,
             font=("Arial", 10)).pack()
    tip_win.update_idletasks()
    w = tip_win.winfo_reqwidth()
    h = tip_win.winfo_reqheight()
    x = min(event.x_root + 12, tip_win.winfo_screenwidth() - w - 8)
    y = event.y_root - h - 18                  # above the pointer so it never covers it
    if y < 0:
        y = event.y_root + 24
    tip_win.wm_geometry("+" + str(max(x, 0)) + "+" + str(y))

def load_image(path, size):
    key = (path, size)
    if key in image_cache:
        return image_cache[key]
    try:
        img = tk.PhotoImage(file=path)
        shrink = max(math.ceil(img.width() / size[0]),
                     math.ceil(img.height() / size[1]), 1)
        if shrink > 1:
            img = img.subsample(shrink)
    except tk.TclError:
        img = None      # image not found -> a placeholder gets drawn
    image_cache[key] = img
    return img

def card_widget(parent, card, size, command=None, label=None, tooltip=False):
    w, h = size
    c = tk.Canvas(parent, width=w, height=h, highlightthickness=1,
                  highlightbackground="#333")
    img = load_image(card.image, size)
    if img is not None:
        c.create_image(w // 2, h // 2, image=img)
    else:
        c.create_rectangle(0, 0, w, h, fill=COLORS[card.type], outline="")
        c.create_text(w // 2, h // 2, text=card.name, width=w - 8,
                      font=("Arial", 8 if w < 80 else 10, "bold"))
    if label:
        c.create_rectangle(0, h - 14, w, h, fill="#222", outline="")
        c.create_text(w // 2, h - 7, text=label, fill="white", font=("Arial", 8))
    if tooltip:
        c.bind("<Enter>", lambda e: show_tip(e, card))
        c.bind("<Leave>", lambda e: hide_tip())
    if command is not None:
        c.bind("<Button-1>", lambda e: (hide_tip(), command()))
        c.configure(cursor="hand2")
    return c

def choose_card(title, cards, labels=None):
    # pop-up that makes the player click one card; returns its index
    result = []
    win = tk.Toplevel(root)
    win.title(title)
    win.transient(root)
    win.protocol("WM_DELETE_WINDOW", lambda: None)
    tk.Label(win, text=title, font=("Arial", 12, "bold")).pack(padx=10, pady=6)
    frame = tk.Frame(win)
    frame.pack(padx=10, pady=6)

    def pick(i):
        result.append(i)
        win.destroy()

    for i, card in enumerate(cards):
        lab = labels[i] if labels else None
        w = card_widget(frame, card, BIG, command=lambda i=i: pick(i), label=lab)
        w.grid(row=i // 6, column=i % 6, padx=3, pady=3)
    win.grab_set()
    root.wait_window(win)
    return result[0]

def ask_yes(title, text):
    return messagebox.askyesno(title, text, parent=root)

def stables_label_card(q):
    # a little stand-in card used when choosing a player
    return BasicCorns("bsc", "Player " + str(q + 1), 0, "player")

def update_open_hands():
    # Open Book: a separate window that shows the hands of everyone who has it
    global open_win
    owners = [q for q in range(players) if has_tag(q, "open_hand")]
    if len(owners) == 0:
        if open_win is not None:
            open_win.destroy()
            open_win = None
        return
    if open_win is None or not open_win.winfo_exists():
        open_win = tk.Toplevel(root)
        open_win.title("Open hands")
        open_win.protocol("WM_DELETE_WINDOW", lambda: None)
    for w in open_win.winfo_children():
        w.destroy()
    for q in owners:
        row = tk.Frame(open_win, bd=1, relief="solid")
        row.pack(fill="x", padx=4, pady=3)
        tk.Label(row, text="Player " + str(q + 1) + "'s hand",
                 font=("Arial", 10, "bold"), width=14).pack(side="left")
        for card in hands[q]:
            card_widget(row, card, SMALL).pack(side="left", padx=2, pady=2)


# GAME LOGIC

def unicorn_count(p):
    # how much your unicorns are worth for scoring (Double Unicorn counts as 2)
    n = 0
    for c in stables[p]:
        if is_unicorn(c):
            n += 2 if "counts2" in c.tags else 1
    return n

def can_win(p):
    for c in stables[p]:
        if c.ability == "blind":      # Blinding Light: unicorns don't count
            return False
    return unicorn_count(p) >= WIN_UNICORNS

def hand_limit(p):
    for c in stables[p]:
        if c.ability == "hand5":
            return 5
    return HAND_LIMIT

def enforce_limits():
    # Overcrowding: more than 5 unicorns in the stable -> sacrifice one
    for p in range(players):
        for guard in range(20):
            physical = len([c for c in stables[p] if is_unicorn(c)])
            if not has_tag(p, "overcrowd") or physical <= 5:
                break
            sacrifice_own(p, "Player " + str(p + 1) + " (Tiny Stable): sacrifice a unicorn",
                          is_unicorn)

def neigh_check(p, card):
    # every other player (in order) holding a Neigh may cancel the card
    refresh()
    if has_tag(p, "no_neigh"):            # Yay: can't be neighed
        return False
    for step in range(1, players):
        q = (p + step) % players
        if has_tag(q, "no_instants"):     # Muted: can't play instants
            continue
        neighs = [c for c in hands[q] if c.type == "int"]
        if len(neighs) > 0:
            if ask_yes("Player " + str(q + 1) + " - Neigh?",
                       "Player " + str(p + 1) + " is playing " + card.name +
                       ".\nPlayer " + str(q + 1) + ", play a Neigh to cancel it?"):
                hands[q].remove(neighs[0])
                discard_pile.append(neighs[0])
                # the Neigh itself can be Neighed; if so, it fails and we keep asking
                if neigh_check(q, neighs[0]):
                    continue
                return True
    return False

def play_card(i):
    global actions_left, playing_card, spell_handled
    if hidden or game_over or actions_left < 1:
        return
    p = current
    card = hands[p][i]

    if card.type == "int":
        messagebox.showinfo("Interrupt", "Neigh can only be played on someone else's turn.")
        return
    if card.type == "upg" and has_tag(p, "no_upgrades"):
        messagebox.showinfo("Can't play", "Broken Stable: you can't play upgrade cards.")
        return
    if (is_unicorn(card) or card.type == "upg") and not can_enter(p, card):
        messagebox.showinfo("Can't play", card.name + " can't enter your stable right now.")
        return
    if would_do_nothing(p, card):
        messagebox.showinfo("Can't play", card.name + " would have no effect right now, "
                            "so it can't be played.")
        return

    hands[p].pop(i)
    if neigh_check(p, card):
        discard_pile.append(card)
        messagebox.showinfo("Neigh!", card.name + " was cancelled.")
        actions_left -= 1
        finish_action()
        return

    if is_unicorn(card) or card.type == "upg":
        enter_stable(p, card)
    elif card.type == "spl":
        playing_card = card
        spell_handled = False
        card.ability(p)
        if not spell_handled:
            discard_pile.append(card)
    elif card.type == "dwn":
        k = choose_player("Give " + card.name + " to which player?", exclude=p)
        stables[k].append(card)

    actions_left -= 1
    finish_action()

def draw_action():
    global actions_left
    if hidden or game_over or actions_left < 1:
        return
    draw_card(current)
    actions_left -= 1
    finish_action()

def finish_action():
    global game_over
    enforce_limits()
    refresh()
    # win condition
    for p in range(players):
        if can_win(p):
            game_over = True
            refresh()
            messagebox.showinfo("Game over", "Player " + str(p + 1) + " wins with " +
                                str(unicorn_count(p)) + " unicorns!")
            return
    if actions_left > 0:          # Double Time: still have an action left
        return
    end_turn()

def end_turn():
    global current, hidden, extra_turns
    #end phase: borrowed unicorns go home (Unicorn Lease)
    for owner, c in borrowed[:]:
        for q in range(players):
            if c in stables[q]:
                if q != owner:
                    move_card(c, q, owner)
                break
    borrowed.clear()
    #discard down to the hand limit
    p = current
    while len(hands[p]) > hand_limit(p):
        refresh()
        discard_from_hand(p, "Player " + str(p + 1) + ": discard down to " +
                          str(hand_limit(p)) + " cards")
    if extra_turns > 0:           # Time Warp: same player goes again
        extra_turns -= 1
    else:
        current = (current + 1) % players
    hidden = True
    refresh()

def begin_turn():
    global hidden, actions_left, skip_actions
    if game_over:
        return
    hidden = False
    skip_actions = False
    p = current
    refresh()
    #beginning phase: cards that act on every turn, then your own start-of-turn cards
    for owner in range(players):
        for c in stables[owner][:]:
            if c.begin_any is not None and c in stables[owner]:
                if is_unicorn(c) and triggers_off(owner):
                    continue
                c.begin_any(c, owner, p)
    for c in stables[p][:]:
        if c.begin is not None and c in stables[p]:
            if is_unicorn(c) and triggers_off(p):
                continue
            c.begin(c, p)
    #draw phase
    n = 2 if has_tag(p, "draw2") else 1
    for c in stables[p]:
        if c.ability == "extra_draw":
            n += 1
    for i in range(n):
        draw_card(p)
    #action phase
    actions_left = 2 if has_tag(p, "extra_action") else 1
    if skip_actions:
        actions_left = 0
    refresh()
    if skip_actions:
        finish_action()


# DRAW THE BOARD
status = tk.Label(root, font=("Arial", 13, "bold"))
status.pack(pady=4)

board_outer = tk.Frame(root)
board_outer.pack(fill="both", expand=True, padx=6)
board_canvas = tk.Canvas(board_outer, height=360)
scroll = tk.Scrollbar(board_outer, orient="vertical", command=board_canvas.yview)
board_canvas.configure(yscrollcommand=scroll.set)
scroll.pack(side="right", fill="y")
board_canvas.pack(side="left", fill="both", expand=True)
board = tk.Frame(board_canvas)
board_canvas.create_window((0, 0), window=board, anchor="nw")
board.bind("<Configure>", lambda e: board_canvas.configure(scrollregion=board_canvas.bbox("all")))

piles_label = tk.Label(root, font=("Arial", 10))
piles_label.pack(pady=2)

hand_frame = tk.Frame(root, bd=2, relief="groove")
hand_frame.pack(fill="x", padx=6, pady=6)

def refresh():
    hide_tip()          # the card under the mouse is about to be redrawn
    for w in board.winfo_children():
        w.destroy()
    for w in hand_frame.winfo_children():
        w.destroy()
    update_open_hands()

    # stables
    for p in range(players):
        bg = "#fff3b0" if p == current else "#f0f0f0"
        row = tk.Frame(board, bg=bg, bd=1, relief="solid")
        row.pack(fill="x", pady=2)
        text = "Player " + str(p + 1) + "\n" + str(unicorn_count(p)) + "/" + str(WIN_UNICORNS)
        tk.Label(row, text=text, bg=bg, width=9, font=("Arial", 10, "bold")).pack(side="left")
        for card in stables[p]:
            card_widget(row, card, SMALL).pack(side="left", padx=2, pady=2)

    piles_label.config(text="Deck: " + str(len(deck)) + "   Discard: " +
                       str(len(discard_pile)) + "   Nursery: " + str(len(nursery)))

    # hand
    if game_over:
        status.config(text="Game over!")
        return
    if hidden:
        status.config(text="Pass to Player " + str(current + 1))
        tk.Button(hand_frame, text="Player " + str(current + 1) + " is ready - start turn",
                  font=("Arial", 12), command=begin_turn).pack(pady=20)
        return

    status.config(text="Player " + str(current + 1) + "'s turn - " + str(actions_left) +
                  " action(s) left: play a card or draw one")
    tk.Button(hand_frame, text="Draw a card\n(use your action)", command=draw_action).pack(side="left", padx=8)
    for i, card in enumerate(hands[current]):
        card_widget(hand_frame, card, BIG, command=lambda i=i: play_card(i),
                    tooltip=True).pack(side="left", padx=3, pady=4)


# SET UP
nursery = build_pile(nursery_templates)
deck = build_pile(main_templates)
random.shuffle(deck)

#baby unicorn choosing
order = 0
while order != players:
    i = choose_card("Player " + str(order + 1) + ": choose your baby unicorn", nursery)
    stables[order].append(nursery.pop(i))
    order += 1

#deal starting hands
for p in range(players):
    for n in range(START_HAND):
        draw_card(p)

# TURN LOOP is handled by the buttons:
# begin_turn() -> action (play_card / draw_action) -> end_turn()
refresh()
root.mainloop()
