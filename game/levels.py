"""The three dungeon floors, written as ASCII maps.

Shared marker legend (spawn points, handled by the game):
    P player start      s slime       x skeleton      a bat       L dungeon lord
    o coin              h heart       k key           C checkpoint brazier
    E exit door         M moving platform (horizontal)   N lift (vertical)
    - | platform rail: how far the platform before it travels

Shared tile legend (see :meth:`game.assets.Assets.tiles`):
    # brick wall        = wooden ledge (one-way)      ^ spikes
    G portcullis (solid, crumbles when the lord falls)
    D/d locked door, bottom/top (solid, opens with a key)
    * torch   c chain   n banner   b bones   (decor)
"""

FLOOR_1 = [
    "                                                                  ",
    "                                                                  ",
    "                                                                  ",
    "                                                                  ",
    "                                                                  ",
    "                                                    a             ",
    "                     a             cc                             ",
    "                                                      o o         ",
    "     o o                 C       ######              =====        ",
    "    =====               ###  k o #n  *#        o o                ",
    "                        ### ==== d  h         =====               ",
    "        P       s   b   ###   s  D##### s       b         s   E   ",
    "######################  ####################   ###################",
    "######################^^####################   ###################",
    "##################################################################",
]

FLOOR_2 = [
    "                                                                  ",
    "                                                                  ",
    "                              a                                   ",
    "                     a                      a                     ",
    "                 c                  c                    a        ",
    "                    o o o                                         ",
    "                    M----                                         ",
    "                         o k o                                    ",
    "         ######         =======                 ######            ",
    "     o o #n*  #       C                   o o k #n  *#            ",
    "     ====d  h    =======                 =====  d  h           o  ",
    "  P      D#####                  x       C     xD#####     s E    ",
    "################   ##################   ##########################",
    "################^^^##################^^^##########################",
    "##################################################################",
]

FLOOR_3 = [
    "                                                                  ",
    "                                                                  ",
    "                                                                  ",
    "              a         a           a                  a          ",
    "                                                                  ",
    "                                                                  ",
    "                                                          G       ",
    "        o o                o o                o o         G       ",
    "       ######             ######             ######       G       ",
    "    ===#n  *#          ===#n  *#          ===#n  *#       G       ",
    "       d  h        k             k           d  h         G       ",
    "   P b D#####        x  C  #####  C x    C   D##### b L   G   E   ",
    "###############   ############   #################################",
    "###############^^^############^^^#################################",
    "##################################################################",
]

# every row of a floor is padded to the same width: trailing spaces are filler
FLOORS = [FLOOR_1, FLOOR_2, FLOOR_3]
