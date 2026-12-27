# Dealer Twin

Bu projede her görev sonunda yaptığın değişiklikleri doğrula, yalnızca görevle ilgili dosyaları commit et ve ayrıca onay istemeden GitHub'daki `github` uzak deposuna geçerli dalı pushla. Ana dal `main`. Güncel tek dosyalı simülasyon çıktılarını ilgili kaynak değişiklikleriyle birlikte gönder.

Push sonrasında GitHub'daki dalın commit kimliğini yerel HEAD ile karşılaştır. Gönderim başarısız olursa kullanıcıya bildir. Force push kullanma.

## Google Drive delivery

For every new or revised proposal, report or Digital Twin release, publish the current pair to the user's designated Drive folder as part of the task. Read its URL with `git config --local --get dealerTwin.driveFolder`. Keep that URL out of the public repository. Use `python3 engineering/tabletop/stage_delivery.py` to prepare just the final PDF and latest standalone Digital Twin HTML with player mode. Update the source paths in that script if the active report or twin changes. Check the HTML offline and the PDF before publishing.

Use the connected Drive tool or the signed-in browser. Upload only the two staged files. Replace the corresponding Drive versions in place, keep their names and links stable, and skip unchanged versions if already verified. Do not upload alternatives, sources, folders or unrelated files. Preserve sharing settings. Verify the folder contents and completed uploads. Report any access or sync failure explicitly. Staging and GitHub push alone do not update Drive.
