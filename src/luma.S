/* Luma Graphics API: compact x86 assembly implementation, MinGW cdecl ABI. */
    .text
    .globl _lg_device_create
_lg_device_create:
    pushl %ebp
    movl %esp, %ebp
    pushl %ebx
    pushl %esi
    pushl %edi
    movl 8(%ebp), %ebx
    movl 12(%ebp), %esi
    testl %ebx, %ebx
    jle .Lcreate_fail
    testl %esi, %esi
    jle .Lcreate_fail
    cmpl $8192, %ebx
    jg .Lcreate_fail
    cmpl $8192, %esi
    jg .Lcreate_fail
    movl %ebx, %eax
    mull %esi
    testl %edx, %edx
    jnz .Lcreate_fail
    shll $2, %eax
    movl %eax, %edi
    pushl $24
    call _malloc
    addl $4, %esp
    testl %eax, %eax
    jz .Lcreate_fail
    movl %eax, %ebx
    pushl %edi
    call _malloc
    addl $4, %esp
    testl %eax, %eax
    jz .Lfree_device
    movl 8(%ebp), %ecx
    movl %ecx, 0(%ebx)
    movl 12(%ebp), %ecx
    movl %ecx, 4(%ebx)
    movl %eax, 8(%ebx)
    movl $0, 12(%ebx)
    movl %ebx, %eax
    jmp .Lcreate_done
.Lfree_device:
    pushl %ebx
    call _free
    addl $4, %esp
.Lcreate_fail:
    xorl %eax, %eax
.Lcreate_done:
    popl %edi
    popl %esi
    popl %ebx
    leave
    ret

    .globl _lg_device_destroy
_lg_device_destroy:
    pushl %ebp
    movl %esp, %ebp
    pushl %ebx
    movl 8(%ebp), %ebx
    testl %ebx, %ebx
    jz .Ldestroy_done
    pushl 8(%ebx)
    call _free
    addl $4, %esp
    pushl %ebx
    call _free
    addl $4, %esp
.Ldestroy_done:
    popl %ebx
    leave
    ret

    .globl _lg_begin
_lg_begin:
    movl 4(%esp), %eax
    testl %eax, %eax
    jz .Lbegin_bad
    cmpl $0, 12(%eax)
    jne .Lbegin_bad
    movl $1, 12(%eax)
    xorl %eax, %eax
    ret
.Lbegin_bad:
    movl $-1, %eax
    ret

    .globl _lg_end
_lg_end:
    movl 4(%esp), %eax
    testl %eax, %eax
    jz .Lend_bad
    cmpl $1, 12(%eax)
    jne .Lend_bad
    movl $0, 12(%eax)
    xorl %eax, %eax
    ret
.Lend_bad:
    movl $-1, %eax
    ret

    .globl _lg_clear
_lg_clear:
    pushl %edi
    movl 8(%esp), %eax
    testl %eax, %eax
    jz .Lclear_bad
    cmpl $1, 12(%eax)
    jne .Lclear_bad
    movl 0(%eax), %ecx
    imull 4(%eax), %ecx
    testl %ecx, %ecx
    jle .Lclear_bad
    movl 8(%eax), %edi
    movl 12(%esp), %eax
    rep stosl
    xorl %eax, %eax
    popl %edi
    ret
.Lclear_bad:
    movl $-1, %eax
    popl %edi
    ret

    .globl _lg_pixel
_lg_pixel:
    pushl %ebp
    movl %esp, %ebp
    pushl %ebx
    movl 8(%ebp), %eax
    testl %eax, %eax
    jz .Lpixel_bad
    cmpl $1, 12(%eax)
    jne .Lpixel_bad
    movl 12(%ebp), %ecx
    testl %ecx, %ecx
    js .Lpixel_bad
    cmpl 0(%eax), %ecx
    jae .Lpixel_bad
    movl 16(%ebp), %edx
    testl %edx, %edx
    js .Lpixel_bad
    cmpl 4(%eax), %edx
    jae .Lpixel_bad
    imull 0(%eax), %edx
    addl %ecx, %edx
    movl 8(%eax), %ebx
    movl 20(%ebp), %ecx
    movl %ecx, (%ebx,%edx,4)
    xorl %eax, %eax
    jmp .Lpixel_done
.Lpixel_bad:
    movl $-1, %eax
.Lpixel_done:
    popl %ebx
    leave
    ret

    .globl _lg_width
_lg_width:
    movl 4(%esp), %eax
    testl %eax, %eax
    jz .Ldim_bad
    movl 0(%eax), %eax
    ret
    .globl _lg_height
_lg_height:
    movl 4(%esp), %eax
    testl %eax, %eax
    jz .Ldim_bad
    movl 4(%eax), %eax
    ret
.Ldim_bad:
    xorl %eax, %eax
    ret

    .globl _lg_pixels
_lg_pixels:
    movl 4(%esp), %eax
    testl %eax, %eax
    jz .Lpixels_bad
    movl 8(%eax), %eax
    ret
.Lpixels_bad:
    xorl %eax, %eax
    ret
