! SPDX-License-Identifier: MIT
! Copyright (c) 2026 Anthony Kendall and the Cairn contributors
! Promises:
! - cairn_plan names every case before cairn_start, which writes the header and plan lines; cairn_begin and
!   cairn_end bracket a case, cairn_check records a failed check, cairn_skip(why) marks the case incomplete with its
!   reason and cairn_finish ends the report and the program.
! - The report is written by the C harness cairn_test.c, so Fortran reports the same lines as C and C++.
module cairn_test
  use, intrinsic :: iso_c_binding
  use, intrinsic :: iso_fortran_env, only: compiler_version
  implicit none
  private
  public :: cairn_plan, cairn_start, cairn_begin, cairn_end, cairn_check, cairn_skip, cairn_finish

  interface
    subroutine c_register(name, body) bind(C, name='cairn_register')
      import :: c_char, c_funptr
      character(kind=c_char), intent(in) :: name(*)
      type(c_funptr), value :: body
    end subroutine
    function c_open(origin, version) bind(C, name='cairn_open') result(status)
      import :: c_char, c_int
      character(kind=c_char), intent(in) :: origin(*), version(*)
      integer(c_int) :: status
    end function
    subroutine c_begin(name) bind(C, name='cairn_begin')
      import :: c_char
      character(kind=c_char), intent(in) :: name(*)
    end subroutine
    subroutine c_end() bind(C, name='cairn_end')
    end subroutine
    subroutine c_check(ok, text, file, line) bind(C, name='cairn_check')
      import :: c_char, c_int
      integer(c_int), value :: ok, line
      character(kind=c_char), intent(in) :: text(*), file(*)
    end subroutine
    subroutine c_skip(why, line) bind(C, name='cairn_skip')
      import :: c_char, c_int
      character(kind=c_char), intent(in) :: why(*)
      integer(c_int), value :: line
    end subroutine
    function c_close() bind(C, name='cairn_close') result(status)
      import :: c_int
      integer(c_int) :: status
    end function
  end interface
contains
  subroutine cairn_plan(name)
    character(*), intent(in) :: name
    call c_register(trim(name)//c_null_char, c_null_funptr)
  end subroutine

  subroutine cairn_start(origin)
    character(*), intent(in) :: origin
    if (c_open(trim(origin)//c_null_char, trim(compiler_version())//c_null_char) /= 0) error stop 2
  end subroutine

  subroutine cairn_begin(name)
    character(*), intent(in) :: name
    call c_begin(trim(name)//c_null_char)
  end subroutine

  subroutine cairn_end()
    call c_end()
  end subroutine

  subroutine cairn_check(ok, text)
    logical, intent(in) :: ok
    character(*), intent(in) :: text
    call c_check(merge(1_c_int, 0_c_int, ok), trim(text)//c_null_char, 'test'//c_null_char, 0_c_int)
  end subroutine

  subroutine cairn_skip(why)
    character(*), intent(in) :: why
    call c_skip(trim(why)//c_null_char, 0_c_int)  ! Fortran gives no line: the skip line says -
  end subroutine

  subroutine cairn_finish()
    integer :: status
    status = c_close()
    if (status /= 0) error stop 1
  end subroutine
end module
