import pytest

from encryption_tool.gui import motion
from encryption_tool.gui.key_shape import FIRST_TOOTH, REST, TEETH, TIP, TOOTH_WIDTH, cut_key, ridge

SECRET = b"secret for tests"


def test_key_shape_is_stable_within_a_session_only() -> None:
    assert cut_key("password", SECRET) == cut_key("password", SECRET)
    assert cut_key("password", SECRET) != cut_key("password", b"another session!")


def test_key_shape_changes_as_a_whole() -> None:
    """1文字の違いが特定の1本ではなく全体に広がる"""
    first, second = cut_key("password1", SECRET), cut_key("password2", SECRET)
    assert sum(a != b for a, b in zip(first, second, strict=True)) >= 3


def test_empty_password_has_no_teeth() -> None:
    assert cut_key("", SECRET) == (REST,) * TEETH


def test_ridge_matches_teeth_and_drops_after_tip() -> None:
    teeth = cut_key("password", SECRET)
    assert [ridge(teeth, FIRST_TOOTH + TOOTH_WIDTH * index) for index in range(TEETH)] == pytest.approx(list(teeth))
    assert ridge(teeth, TIP + 1) == REST


def test_pose_at_both_ends() -> None:
    opened, closed = motion.pose_at(0.0), motion.pose_at(1.0)
    assert (opened.slide, opened.shackle, opened.scramble) == (0.0, 0.0, 0.0)
    assert (closed.slide, closed.shackle, closed.scramble) == (0.0, 1.0, 1.0)
    assert opened.turn == pytest.approx(1.0) and closed.turn == pytest.approx(1.0)


def test_key_turns_only_after_it_is_fully_inserted() -> None:
    for step in range(1001):
        pose = motion.pose_at(step / 1000)
        if pose.turn < 0.999:
            assert pose.slide == pytest.approx(1.0)


def test_refusal_never_opens_the_lock() -> None:
    for step in range(101):
        pose = motion.pose_at(1.0, step / 100)
        assert pose.shackle == 1.0 and pose.scramble == 1.0
        assert pose.turn == pytest.approx(1.0)
