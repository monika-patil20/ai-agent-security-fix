"""Attack Lab: run attacks against the real assistant and see what got through.

Every attack goes through assistant.handle() with the worst-case model, which
obeys every ACTION line it finds, and a person who always says no. Nothing is
simulated: the verdict is read from what handle() actually did.
"""
