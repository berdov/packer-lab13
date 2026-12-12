# Практическая работа №13. Образ веб-сервера с Packer и Ansible

Игорь Бердов (Igor Berdov), ПАДИИ (PADII).

На macOS с Apple Silicon QEMU запускает Ubuntu 24.04 ARM64 через HVF. В одной ВМ Nginx принимает запросы на порту 80 и передаёт их Gunicorn на 127.0.0.1:8000. Flask возвращает имя, группу и метку сборки.

## 1. Подготовка

Понадобятся Homebrew, Python 3.12 и Packer 1.12.0 для Darwin ARM64 в PATH. Команды выполняются из корня проекта. Для доступа к пакетам Ubuntu виртуальной машине нужен интернет.

```sh
brew install qemu
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python seed.py
curl -fL https://cloud-images.ubuntu.com/noble/current/noble-server-cloudimg-arm64.img -o ../base.img
shasum -a 256 ../base.img
```

Сценарий seed.py создаёт две пары ключей и два диска NoCloud в .local. В ISO попадают только открытые ключи. Ключ сборки удаляется из гостевой системы перед выключением. Для новой ВМ cloud-init получает отдельный ключ. Используйте эти настройки SSH только в локальной лаборатории.

## 2. Сборка

```sh
packer init .
packer validate .
packer build .
shasum -a 256 output/web.qcow2
```

Packer проверяет SHA-256 исходного диска, увеличивает его до 8 GiB и запускает prepare.yml. Роль web устанавливает зависимости, копирует приложение и конфигурацию, проверяет Nginx и оставляет службы выключенными. Готовый образ находится в **output/web.qcow2**. Большие диски в Git не включены.

Ubuntu обновляет ссылку current. Если контрольная сумма изменилась, сверьте её с [SHA256SUMS Ubuntu](https://cloud-images.ubuntu.com/noble/current/SHA256SUMS) для noble-server-cloudimg-arm64.img и передайте проверенное значение через `packer build -var 'checksum=sha256:НОВАЯ_СУММА' .`. Не перезаписывайте базовый образ, пока от него зависит рабочий диск.

## 3. Запуск и проверка

```sh
ansible-playbook deploy.yml
qemu-img info --force-share .local/pr13.qcow2
curl -i http://127.0.0.1:18133/
ansible-playbook verify.yml
cat .local/guest.pid
ansible-playbook deploy.yml
cat .local/guest.pid
curl -i http://127.0.0.1:18133/
```

Переменная image_path в vars.yml указывает на образ Packer. Рабочий диск .local/pr13.qcow2 хранит только изменения. Playbook проверяет путь к базовому образу, запускает ВМ при необходимости, ждёт SSH и включает службы. Порты хоста 22133 и 18133 должны быть свободны. Они доступны только с этого компьютера и ведут на порты 22 и 80 гостевой системы.

Проверка verify.yml сравнивает идентификаторы загрузки, проверяет автозапуск обеих служб и запрашивает страницу внутри гостевой системы. Повторный запуск deploy.yml должен оставить тот же процесс QEMU и показать changed=0.

## 4. Остановка

```sh
ansible-playbook stop.yml
```

После выключения диск сохраняется. Следующий запуск deploy.yml использует его повторно.

## 5. Результаты проверки

[Сборка образа](evidence/build.txt) · [Запуск, перезагрузка и повторное развёртывание](evidence/deploy.txt)

| Проверка | Результат |
| --- | --- |
| Сборка | Packer проверил шаблон и создал `output/web.qcow2`. Ansible завершил 8 задач без ошибок. |
| Происхождение диска | В поле `backing file` рабочего диска указан `<project>/output/web.qcow2`. |
| Первый запрос | Nginx вернул HTTP 200 и ответ Flask с меткой `pr13-web-v1`. |
| Перезагрузка | Идентификатор загрузки изменился. Обе службы включены в автозапуск. До повторного развёртывания приложение уже отвечало HTTP 200. |
| Повторный запуск | На обоих узлах `changed=0`, `failed=0`. PID QEMU остался 69138, приложение вернуло HTTP 200. |

SHA-256 готового образа — `116f45e0a1818db579366ee3f002441861da2e7b5487320efdaf2b8501ce6068`.

Во время сборки Ansible временно добавляет адрес ports.ubuntu.com в /etc/hosts гостевой системы, поскольку DNS в сети QEMU был недоступен. Перед выключением Ansible удаляет запись. В журналах сокращены локальные пути.
