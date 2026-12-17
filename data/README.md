# Источник данных

BEIR SciFact: https://huggingface.co/datasets/BeIR/scifact
Архив исходного набора: https://public.ukp.informatik.tu-darmstadt.de/thakur/BEIR/datasets/scifact.zip

Источник атрибутирован в корневом README и статье. Полные исходные тексты в репозиторий не включаются. Для воспроизведения скачайте и распакуйте архив. Проверка исходных файлов по SHA-256 — в scripts/prepare_data.py и manifest.json. Выбран весь корпус, все ID официального раздела test, и все оценки test.tsv; не использовались train и случайный отбор. CSV qrels — тот же эталон в другом формате.
