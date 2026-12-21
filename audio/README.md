В журнале PipeWire hw:0,0 отсутствовал при запуске. После появления PCM ручной перезапуск восстановил узлы из /etc/pipewire/pipewire.conf.d/99-tb330xu-speakers.conf. Маршруты задаёт /usr/libexec/tb330fu-audio.sh. Микшер усилителей не менять. alsaucm listcards вернул ошибку conf.virt.d.
Тест при малой громкости
    pw-play /usr/share/sounds/alsa/Front_Center.wav
    timeout -s INT 3 pw-record --rate=48000 --channels=2 /tmp/fox-test.wav
    pw-play /tmp/fox-test.wav
    rm /tmp/fox-test.wav
После сна проверить wpctl status и повторить. Автозапуск выполняет fox-sound.service, см. docs/autostart.md.
