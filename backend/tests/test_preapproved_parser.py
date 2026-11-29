import pytest
from app.config import settings
from app.services.preapproved_parser import PreapprovedLessonsParser


def test_missing_course_file_gives_no_lessons(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "BASE_DIR", tmp_path)
    monkeypatch.setattr(PreapprovedLessonsParser, "_cached_lessons", {})
    assert PreapprovedLessonsParser.parse_all() == {}


@pytest.mark.course_material
def test_parse_all_lessons():
    lessons = PreapprovedLessonsParser.parse_all(force_reload=True)
    assert len(lessons) == 6
    
    for topic_num in range(1, 7):
        assert topic_num in lessons
        lesson = lessons[topic_num]
        assert "topic_number" in lesson
        assert "raw_text" in lesson
        assert "char_count" in lesson
        assert "line_count" in lesson
        assert lesson["char_count"] > 1000
        assert len(lesson["raw_text"]) > 0

@pytest.mark.course_material
def test_topic_6_structure():
    lessons = PreapprovedLessonsParser.parse_all()
    topic6 = lessons[6]
    assert "TRANSCRIPCIÓN MAGISTRAL: TEMA 6" in topic6["raw_text"]
    assert "Módulo III" in topic6["raw_text"]
    assert "Salbuchi" in topic6["raw_text"]
