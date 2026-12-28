.intel_syntax noprefix
.text
.global patch_fallback
patch_fallback:
    test eax, eax
    je .Ldone
    cmp dword ptr [rbx], 1
    jne .Ldown
    cmp r12, 13
    je .Ldone
    shr r15d, 1
    adc r15d, 0
    jmp .Ldone
.Ldown:
    cmp dword ptr [rbx], 0
    jne .Ldone
    cmp r12, 13
    jne .Ldone
    shl r15d, 1
    .org 47, 0x90
.Ldone:
