from aiogram.fsm.state import State, StatesGroup


class ProfileStates(StatesGroup):
    waiting_first_name = State()
