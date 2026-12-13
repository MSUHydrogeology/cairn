! SPDX-License-Identifier: MIT
! Copyright (c) 2026 Anthony Kendall and the Cairn contributors
module groundwater
  use, intrinsic :: iso_c_binding, only: c_double, c_null_char
  use, intrinsic :: ieee_arithmetic, only: ieee_is_finite
  use case_json
  implicit none
  private
  integer, parameter, public :: dp = c_double
  integer, parameter, public :: GW_OK = 0, GW_CASE = 1, GW_BALANCE = 2, GW_IO = 3

  ! LAPACK (Accelerate on the Mac): factor and solve a symmetric positive definite tridiagonal system.
  interface
    subroutine dpttrf(n, d, e, info)
      import :: c_double
      integer, intent(in) :: n
      real(c_double), intent(inout) :: d(*), e(*)
      integer, intent(out) :: info
    end subroutine
    subroutine dpttrs(n, nrhs, d, e, b, ldb, info)
      import :: c_double
      integer, intent(in) :: n, nrhs, ldb
      real(c_double), intent(in) :: d(*), e(*)
      real(c_double), intent(inout) :: b(ldb, *)
      integer, intent(out) :: info
    end subroutine
  end interface

  ! The cell centers, the heads at each requested step (a column each), the budget of every step (a column of six)
  ! and the wall seconds of setup, the time steps and the balance checks.
  type, public :: solution_t
    integer(8) :: cells = 0, steps = 0
    integer(8), allocatable :: output_steps(:)
    real(dp), allocatable :: x_m(:), heads(:, :), budget(:, :)
    real(dp) :: phase_seconds(3) = 0.0_dp
  end type

  public :: solve, head_index, itoa
contains
  ! Promises:
  ! - head_index gives the column of `heads` that holds output step `step`, or 0 when it was not requested.
  pure function head_index(sol, step) result(index)
    type(solution_t), intent(in) :: sol
    integer(8), intent(in) :: step
    integer :: index
    index = findloc(sol%output_steps, step, dim=1)
  end function

  pure logical function positive(v)
    real(dp), intent(in) :: v
    positive = ieee_is_finite(v) .and. v > 0.0_dp
  end function

  pure logical function within_balance(error, scale)
    real(dp), intent(in) :: error, scale
    within_balance = ieee_is_finite(error) .and. ieee_is_finite(scale) .and. abs(error) <= 1.0e-9_dp * max(scale, 1.0_dp)
  end function

  ! Use the SPEC.md fields of a case and return centers, requested heads and budget rates.
  ! Promises:
  ! - solve conserves water with backward Euler, half-cell fixed-head faces, series resistance at interfaces,
  !   inward-signed end rates and one cell extraction.
  ! - The solution holds exactly the requested output steps. Each budget column has left, right, recharge, well,
  !   storage and residual rates in order.
  ! - A well on a cell face goes to the right-hand cell by the SPEC.md floating-point tie rule. The right end belongs
  !   to the final cell.
  ! - An invalid case field, including overflow at the final time, gives status GW_CASE and a failed balance gives
  !   GW_BALANCE, each with a message.
  ! - phase_seconds gives the wall time of setup, stepping and the balance checks.
  subroutine solve(m, sol, status, message)
    type(cj_case), intent(in) :: m
    type(solution_t), intent(out) :: sol
    integer, intent(out) :: status
    character(:), allocatable, intent(out) :: message
    integer(8) :: n, steps, step, i, split, pumped, next_output
    real(dp) :: width, dt, storage_per_m, storage, position, rounded, coordinate, nearest
    real(dp) :: recharge, pumping, end_rate(2), conductance(2), value(2)
    real(dp), allocatable :: trans(:), face(:), diag(:), source(:), multiplier(:), head(:), next(:)
    integer :: order, info
    real(dp), allocatable :: net(:), scale(:)
    integer(8) :: end_cell(2), started, stepping, checking, finished, rate
    logical :: fixed(2)
    call system_clock(started, rate)
    status = GW_OK
    message = ''
    n = m%cells
    steps = m%steps
    if (m%id(1) == c_null_char) call refuse('id must be a nonempty string'); if (status /= GW_OK) return
    if (n < 2) call refuse('cells must be an integer of at least 2'); if (status /= GW_OK) return
    if (steps < 1) call refuse('steps must be an integer of at least 1'); if (status /= GW_OK) return
    if (m%n_output < 1) call refuse('output_steps must be increasing integers from zero through steps')
    if (status /= GW_OK) return
    do i = 1, m%n_output
      if (m%output_steps(i) < 0 .or. m%output_steps(i) > steps) call refuse('output_steps must be increasing integers from zero through steps')
      if (i > 1) then
        if (m%output_steps(i) <= m%output_steps(i - 1)) call refuse('output_steps must be increasing integers from zero through steps')
      end if
      if (status /= GW_OK) return
    end do
    if (.not. (positive(m%length_m) .and. positive(m%dt_day) .and. positive(m%storativity) .and. positive(m%thickness_m) &
        .and. positive(m%k_left_m_day) .and. positive(m%k_right_m_day))) then
      call refuse('a length, step, storage or conductivity field must be a positive finite number')
      return
    end if
    if (.not. ieee_is_finite(real(steps, dp) * m%dt_day)) then
      call refuse('final time (steps times dt_day) must be finite')
      return
    end if
    if (.not. (ieee_is_finite(m%initial_head_m) .and. ieee_is_finite(m%interface_m) .and. ieee_is_finite(m%recharge_m_day) &
        .and. ieee_is_finite(m%left_value) .and. ieee_is_finite(m%right_value))) then
      call refuse('a head, rate or position field must be a finite number')
      return
    end if
    width = m%length_m / real(n, dp)
    dt = m%dt_day
    storage_per_m = m%storativity * width
    storage = storage_per_m / dt
    position = m%interface_m / width
    rounded = anint(position)
    if (.not. (0.0_dp < rounded .and. rounded < real(n, dp) .and. abs(position - rounded) <= 64.0_dp * epsilon(1.0_dp) * real(n, dp))) then
      call refuse('interface_m must be on an interior cell face')
      return
    end if
    split = int(rounded, 8)
    if (.not. (m%well_x_m >= 0.0_dp .and. m%well_x_m <= m%length_m .and. m%well_extraction_m2_day >= 0.0_dp &
        .and. ieee_is_finite(m%well_extraction_m2_day))) then
      call refuse('well requires x_m within the domain and nonnegative extraction')
      return
    end if
    coordinate = (m%well_x_m / m%length_m) * real(n, dp)
    nearest = anint(coordinate)
    if (0.0_dp < nearest .and. nearest < real(n, dp) .and. abs(coordinate - nearest) <= 8.0_dp * epsilon(1.0_dp) * max(abs(coordinate), 1.0_dp)) &
      coordinate = nearest
    pumped = min(floor(coordinate, 8) + 1, n)   ! one-based cell
    recharge = m%recharge_m_day * m%length_m
    pumping = m%well_extraction_m2_day

    allocate(trans(n), face(n - 1), diag(n), source(n), multiplier(n - 1), head(n), next(n))
    trans(:split) = m%thickness_m * m%k_left_m_day
    trans(split + 1:) = m%thickness_m * m%k_right_m_day
    face = 1.0_dp / (width / (2.0_dp * trans(:n - 1)) + width / (2.0_dp * trans(2:)))
    diag = storage
    diag(2:) = diag(2:) + face
    diag(:n - 1) = diag(:n - 1) + face
    source = m%recharge_m_day * width
    source(pumped) = source(pumped) - pumping
    end_cell = [1_8, n]
    fixed = [m%left_is_head /= 0, m%right_is_head /= 0]
    value = [m%left_value, m%right_value]
    conductance = merge(2.0_dp * trans(end_cell) / width, 0.0_dp, fixed)
    diag(end_cell) = diag(end_cell) + conductance
    source(end_cell) = source(end_cell) + merge(conductance * value, value, fixed)
    ! The matrix is symmetric positive definite and tridiagonal: factor it once, reuse it at every step.
    order = int(n)
    multiplier = -face
    call dpttrf(order, diag, multiplier, info)
    if (info /= 0) then
      status = GW_BALANCE
      message = 'BalanceError: the flow matrix is not positive definite'
      return
    end if

    call system_clock(stepping)
    sol%cells = n
    sol%steps = steps
    sol%output_steps = m%output_steps(1:m%n_output)
    allocate(sol%x_m(n), sol%heads(n, m%n_output), sol%budget(6, steps))
    sol%x_m = ([(real(i - 1, dp), i = 1, n)] + 0.5_dp) * width
    head = m%initial_head_m
    next_output = 1
    if (m%output_steps(1) == 0) then
      sol%heads(:, 1) = head
      next_output = 2
    end if
    do step = 1, steps
      next = source + storage * head
      call dpttrs(order, 1, diag, multiplier, next, order, info)
      end_rate = merge(conductance * (value - next(end_cell)), value, conductance /= 0.0_dp)
      sol%budget(1:5, step) = [end_rate(1), end_rate(2), recharge, pumping, storage * sum(next - head)]
      head = next
      if (next_output <= m%n_output) then
        if (m%output_steps(next_output) == step) then
          sol%heads(:, next_output) = head
          next_output = next_output + 1
        end if
      end if
    end do
    call system_clock(checking)
    sol%budget(6, :) = sol%budget(1, :) + sol%budget(2, :) + sol%budget(3, :) - sol%budget(4, :) - sol%budget(5, :)
    do step = 1, steps
      if (.not. within_balance(sol%budget(6, step), sum(abs(sol%budget(1:5, step))))) then
        status = GW_BALANCE
        message = 'BalanceError: water balance failed at step ' // itoa(step)
        return
      end if
    end do
    net = sol%budget(1, :) + sol%budget(2, :) + sol%budget(3, :) - sol%budget(4, :)
    scale = abs(sol%budget(1, :)) + abs(sol%budget(2, :)) + abs(sol%budget(3, :)) + abs(sol%budget(4, :))
    if (.not. within_balance(storage_per_m * sum(head - m%initial_head_m) - dt * sum(net), dt * sum(scale))) then
      status = GW_BALANCE
      message = 'BalanceError: water balance failed over the full run'
    end if
    call system_clock(finished)
    sol%phase_seconds = real([stepping - started, checking - stepping, finished - checking], dp) / real(rate, dp)
  contains
    subroutine refuse(text)
      character(*), intent(in) :: text
      status = GW_CASE
      message = text
    end subroutine
  end subroutine

  ! Promises:
  ! - itoa gives the decimal text of a whole number, with no padding.
  function itoa(value) result(text)
    integer(8), intent(in) :: value
    character(:), allocatable :: text
    character(24) :: buffer
    write(buffer, '(I0)') value
    text = trim(buffer)
  end function
end module
