from src.powerbi import MODEL, configure_powerbi


def test_configure_powerbi_writes_project_path(tmp_path):
    f = tmp_path / MODEL
    f.parent.mkdir(parents=True)
    f.write_text('expression DossierProjet = "C:\\ancien" meta [IsParameterQuery=true]\n', encoding="utf-8")
    configure_powerbi(tmp_path)
    configure_powerbi(tmp_path)  # relancer le pipeline ne change plus rien
    assert f.read_text(encoding="utf-8") == f'expression DossierProjet = "{tmp_path}" meta [IsParameterQuery=true]\n'


def test_configure_powerbi_without_report(tmp_path):
    assert "introuvable" in configure_powerbi(tmp_path)
