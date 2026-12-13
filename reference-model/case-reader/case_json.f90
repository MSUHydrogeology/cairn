! SPDX-License-Identifier: MIT
! Copyright (c) 2026 Anthony Kendall and the Cairn contributors
! Promises:
! - cj_case mirrors the C struct of case_json.h field for field.
module case_json
  use, intrinsic :: iso_c_binding
  implicit none
  private
  integer, parameter, public :: CJ_MAX_STEPS = 256, CJ_ERROR = 256

  type, bind(C), public :: cj_case
    character(kind=c_char) :: id(64)
    real(c_double) :: length_m
    integer(c_long) :: cells
    real(c_double) :: thickness_m, storativity, interface_m, k_left_m_day, k_right_m_day, initial_head_m
    integer(c_int) :: left_is_head
    real(c_double) :: left_value
    integer(c_int) :: right_is_head
    real(c_double) :: right_value
    real(c_double) :: recharge_m_day, well_x_m, well_extraction_m2_day, dt_day
    integer(c_long) :: steps
    integer(c_int) :: n_output
    integer(c_long) :: output_steps(CJ_MAX_STEPS)
  end type

  interface
    function c_count(path, key, error) bind(C, name='cj_count') result(count)
      import :: c_char, c_int
      character(kind=c_char), intent(in) :: path(*), key(*)
      character(kind=c_char), intent(out) :: error(*)
      integer(c_int) :: count
    end function
    function c_case_at(path, key, index, out, error) bind(C, name='cj_case_at') result(status)
      import :: c_char, c_int, cj_case
      character(kind=c_char), intent(in) :: path(*), key(*)
      integer(c_int), value :: index
      type(cj_case), intent(out) :: out
      character(kind=c_char), intent(out) :: error(*)
      integer(c_int) :: status
    end function
    function c_integer(path, key, out, error) bind(C, name='cj_integer') result(status)
      import :: c_char, c_int, c_long
      character(kind=c_char), intent(in) :: path(*), key(*)
      integer(c_long), intent(out) :: out
      character(kind=c_char), intent(out) :: error(*)
      integer(c_int) :: status
    end function
  end interface

  public :: load_case_file, study_count, whole_number, case_id
contains
  function message_text(buffer) result(text)
    character(kind=c_char), intent(in) :: buffer(CJ_ERROR)
    character(:), allocatable :: text
    integer :: n
    n = 0
    do while (n < CJ_ERROR)
      if (buffer(n + 1) == c_null_char) exit
      n = n + 1
    end do
    allocate(character(n) :: text)
    text = transfer(buffer(1:n), text)
  end function

  ! Promises:
  ! - case_id gives the id of a case as text.
  function case_id(model) result(text)
    type(cj_case), intent(in) :: model
    character(:), allocatable :: text
    integer :: n
    n = 0
    do while (n < 64)
      if (model%id(n + 1) == c_null_char) exit
      n = n + 1
    end do
    allocate(character(n) :: text)
    text = transfer(model%id(1:n), text)
  end function

  ! Read case `index` (zero-based) of the array `key` of the file; an empty `key` reads the file as one case.
  ! Promises:
  ! - load_case_file reads through the C reader (case_json.c), which refuses anything outside the closed schema of
  !   SPEC.md, and gives back its message.
  logical function load_case_file(path, key, index, model, message)
    character(*), intent(in) :: path, key
    integer, intent(in) :: index
    type(cj_case), intent(out) :: model
    character(:), allocatable, intent(out) :: message
    character(kind=c_char) :: error(CJ_ERROR)
    error = c_null_char
    load_case_file = c_case_at(trim(path)//c_null_char, trim(key)//c_null_char, int(index, c_int), model, error) == 0
    message = message_text(error)
  end function

  ! The number of cases in the array `key` of the file, or -1.
  ! Promises:
  ! - study_count reads through the C reader (case_json.c), which refuses anything outside the closed schema of
  !   SPEC.md, and gives back its message.
  integer function study_count(path, key, message)
    character(*), intent(in) :: path, key
    character(:), allocatable, intent(out) :: message
    character(kind=c_char) :: error(CJ_ERROR)
    error = c_null_char
    study_count = int(c_count(trim(path)//c_null_char, trim(key)//c_null_char, error))
    message = message_text(error)
  end function

  ! A whole-number field (`warmups`, `repetitions`) of a workload file; false when the file refuses.
  ! Promises:
  ! - whole_number reads through the C reader (case_json.c), which refuses anything outside the closed schema of
  !   SPEC.md, and gives back its message.
  logical function whole_number(path, key, value, message)
    character(*), intent(in) :: path, key
    integer, intent(out) :: value
    character(:), allocatable, intent(out) :: message
    character(kind=c_char) :: error(CJ_ERROR)
    integer(c_long) :: found
    error = c_null_char
    found = 0
    whole_number = c_integer(trim(path)//c_null_char, trim(key)//c_null_char, found, error) == 0
    value = int(found)
    message = message_text(error)
  end function
end module
