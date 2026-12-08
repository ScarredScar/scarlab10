section .data
    msg_rows db "Terminal Rows (Height): "
    msg_rows_len equ $ - msg_rows

    msg_cols db 10, "Terminal Cols (Width):  "
    msg_cols_len equ $ - msg_cols

    newline db 10

section .bss
    ; Выделяем 8 байт под структуру winsize (4 слова по 2 байта)
    winsize resw 4
    ; Буфер на 6 байт для преобразования числа в строку ASCII
    num_str resb 6

section .text
    global _start

_start:
    ; --- ШАГ 1: Прямой вызов драйвера устройства через sys_ioctl ---
    mov rax, 16             ; Номер системного вызова sys_ioctl (x86-64)
    mov rdi, 1              ; Дескриптор файла: 1 (stdout -> терминал)
    mov rsi, 0x5413         ; Управляющий код TIOCGWINSZ (запрос размеров окна)
    mov rdx, winsize        ; Указатель на структуру в .bss
    syscall                 ; Переход в Ring 0

    ; --- ШАГ 2: Вывод количества строк (ws_row) ---
    mov rax, 1              ; sys_write
    mov rdi, 1              ; stdout
    mov rsi, msg_rows
    mov rdx, msg_rows_len
    syscall

    movzx rax, word [winsize] ; Извлекаем первые 2 байта (смещение +0)
    call print_number

    ; --- ШАГ 3: Вывод количества столбцов (ws_col) ---
    mov rax, 1              ; sys_write
    mov rdi, 1              ; stdout
    mov rsi, msg_cols
    mov rdx, msg_cols_len
    syscall

    movzx rax, word [winsize + 2] ; Извлекаем вторые 2 байта (смещение +2)
    call print_number

    ; Завершающий перевод строки
    mov rax, 1
    mov rdi, 1
    mov rsi, newline
    mov rdx, 1
    syscall

    ; --- ШАГ 4: Корректное завершение процесса ---
    mov rax, 60             ; sys_exit
    xor rdi, rdi            ; Код возврата 0
    syscall

; -------------------------------------------------------------------------
; Подпрограмма print_number: переводит беззнаковое число из RAX в ASCII
; -------------------------------------------------------------------------
print_number:
    mov rcx, num_str + 5    ; Указываем на конец буфера
    mov rbx, 10             ; Делитель
    xor r8, r8              ; Счетчик цифр

.convert_loop:
    xor rdx, rdx            ; Очищаем старшую часть перед делением
    div rbx                 ; RAX / 10
    add dl, '0'             ; Превращаем остаток в ASCII
    mov [rcx], dl           ; Записываем в буфер
    dec rcx                 ; Сдвигаем указатель влево
    inc r8                  ; Увеличиваем счетчик
    test rax, rax           ; Проверяем, стало ли частное 0
    jnz .convert_loop       ; Если нет, продолжаем

    ; Выводим строку
    inc rcx                 ; Корректируем указатель
    mov rax, 1              ; sys_write
    mov rdi, 1              ; stdout
    mov rsi, rcx            ; Адрес начала числа
    mov rdx, r8             ; Длина числа
    syscall
    ret
