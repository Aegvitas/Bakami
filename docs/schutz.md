# Integrationsschutz

Am 11.12.2026 wurde auf dem neu initialisierten Repository nach Prüfung der zuvor leeren Regelmenge das Ruleset „Bakami · geprüfte Integration“ angelegt. Seine Bedingungen gelten für `refs/heads/main`, ohne Bypass-Akteure. Es verlangt einen PR, aufgelöste Reviewthreads, eine aktuelle Integrationsbasis und drei commitgebundene Prüfungen. Die Zahl der nativen GitHub-Pflichtgenehmigungen beträgt in dieser neuen Konfiguration null. Die unabhängige technische Prüfung wird mit Berichtlink über `bakami/review` nachgewiesen. Bestehende oder später ergänzte Approval-Regeln zusätzlich erfüllen. [Aktives Ruleset](https://github.com/Aegvitas/Bakami/rules/29269345)

| Kontext | Wer die Freigabe erteilen darf |
|---|---|
| bakami/build-test | Vorgesehener Integrationsschritt nach tatsächlichem erfolgreichen Prüfprozess und Fallauswertung |
| bakami/review | Integrationsschritt nach separatem Review des identischen Stands und Klärung wesentlicher Findings |
| bakami/evidence | Integrationsschritt nach Prüfung von Kriterien, IDs, Versionen, Profilen, Fallresultaten und dauerhaftem Bericht |

Ein GitHub-Statuskontext mit beliebiger zulässiger Quelle bindet den Namen und Head. Wer mit passenden Status-Schreibrechten handelt, ist damit technisch vertrauenswürdig zu halten. Der GitHub-Account ist kein Nachweis für die Unabhängigkeit zweier KI-Ausführungen. Der Worker braucht weder Repo-Push- noch Integrationsrechte.

Bei Übertragung zuerst die wirksamen Regeln lesen. Wenn dieses Ruleset für die neue Branch wirklich fehlt, sein Ziel geprüft und seine Anlage autorisiert ist, kann der geprüfte JSON-Body einmalig per API angelegt werden. Eine bereits vorhandene Regel wird nicht überschrieben.

```powershell
gh api repos/Aegvitas/Bakami/rules/branches/main
gh api --paginate repos/Aegvitas/Bakami/rulesets
gh api --method POST repos/Aegvitas/Bakami/rulesets --input workflow/integration-ruleset.json
```

Im normalen Lauf den erwarteten Head beim Merge mitgeben. Aktuelle Base, zuständige Checks, Reviewentscheidung und Merge-Commit zurücklesen. Wenn eine Queue vorgeschrieben ist, die Freigabe erst nach erfolgreichem Queue-Prüfpfad und bestätigtem Merge verbuchen. Die mitgelieferte `verify.yml` versteht `merge_group`; die Zulässigkeit des gesamten Queue-Pfads muss vor einem Wechsel vom hier vorgeschlagenen direkten Servermerge nachgewiesen werden. Fehlende Checks und ausstehende native Approvals bleiben blockierend.
