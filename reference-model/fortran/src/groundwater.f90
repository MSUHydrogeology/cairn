! SPDX-License-Identifier: MIT
! Copyright (c) 2026 Anthony Kendall and the Cairn contributors
module groundwater
  use, intrinsic :: iso_c_binding, only: c_double, c_null_char
  use, intrinsic :: ieee_arithmetic, only: ieee_is_finite, ieee_rint
  use case_json
  implicit none
  private
  integer, parameter, public :: dp = c_double
  real(dp), parameter, public :: epsilon_dp = 2.0_dp**(-52)
  integer, parameter, public :: GW_OK = 0, GW_CASE = 1, GW_BALANCE = 2, GW_IO = 3

  ! The cell centers, the heads at each requested step (a column each) and the budget of every step (a column of six).
  type, public :: solution_t
    integer(8) :: cells = 0, steps = 0
    integer(8), allocatable :: output_steps(:)
    real(dp), allocatable :: x_m(:), heads(:, :), budget(:, :)
  end type

  public :: fsum, solve, head_index, itoa
contains
  ! Sum of finite numbers by Shewchuk's partials, so storage and residual do not depend on term order.
  ! Promises:
  ! - fsum sums finite numbers by exact partials, so the total does not depend on term order.
  pure function fsum(values) result(total)
    real(dp), intent(in) :: values(:)
    real(dp) :: total, partials(64), x, y, high, low
    integer :: used, kept, i, k
    used = 0
    do k = 1, size(values)
      x = values(k)
      kept = 0
      do i = 1, used
        y = partials(i)
        if (abs(x) < abs(y)) then
          high = x; x = y; y = high
        end if
        high = x + y
        low = y - (high - x)
        if (low /= 0.0_dp) then
          kept = kept + 1
          partials(kept) = low
        end if
        x = high
      end do
      used = kept + 1
      partials(used) = x
    end do
    total = 0.0_dp
    do i = 1, used
      total = total + partials(i)
    end do
  end function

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
  subroutine solve(m, sol, status, message)
    type(cj_case), intent(in) :: m
    type(solution_t), intent(out) :: sol
    integer, intent(out) :: status
    character(:), allocatable, intent(out) :: message
    integer(8) :: n, steps, step, i, split, pumped, next_output
    real(dp) :: width, dt, storage_per_m, storage, position, rounded, coordinate, nearest
    real(dp) :: storage_rate, recharge, pumping, residual, end_rate(2), conductance(2), value(2)
    real(dp), allocatable :: trans(:), face(:), diag(:), source(:), factor(:), head(:), next(:), change(:)
    real(dp), allocatable :: net(:), scale(:)
    integer(8) :: end_cell(2)
    logical :: fixed(2)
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
    rounded = ieee_rint(position)
    if (.not. (0.0_dp < rounded .and. rounded < real(n, dp) .and. abs(position - rounded) <= 64.0_dp * epsilon_dp * real(n, dp))) then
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
    nearest = ieee_rint(coordinate)
    if (0.0_dp < nearest .and. nearest < real(n, dp) .and. abs(coordinate - nearest) <= 8.0_dp * epsilon_dp * max(abs(coordinate), 1.0_dp)) &
      coordinate = nearest
    pumped = min(floor(coordinate, 8) + 1, n)   ! one-based cell
    recharge = m%recharge_m_day * m%length_m
    pumping = m%well_extraction_m2_day

    allocate(trans(n), face(n - 1), diag(n), source(n), factor(n - 1), head(n), next(n), change(n))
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
    ! Thomas factorization for off-diagonal entries -face, reused at every step.
    do i = 1, n - 1
      factor(i) = face(i) / diag(i)
      diag(i + 1) = diag(i + 1) - factor(i) * face(i)
    end do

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
      do i = 1, n - 1
        next(i + 1) = next(i + 1) + factor(i) * next(i)
      end do
      next(n) = next(n) / diag(n)
      do i = n - 1, 1, -1
        next(i) = (next(i) + face(i) * next(i + 1)) / diag(i)
      end do
      end_rate = merge(conductance * (value - next(end_cell)), value, conductance /= 0.0_dp)
      change = next - head
      storage_rate = storage * fsum(change)
      residual = fsum([end_rate(1), end_rate(2), recharge, -pumping, -storage_rate])
      if (.not. within_balance(residual, fsum(abs([end_rate(1), end_rate(2), recharge, pumping, storage_rate])))) then
        status = GW_BALANCE
        message = 'BalanceError: water balance failed at step ' // itoa(step)
        return
      end if
      sol%budget(:, step) = [end_rate(1), end_rate(2), recharge, pumping, storage_rate, residual]
      head = next
      if (next_output <= m%n_output) then
        if (m%output_steps(next_output) == step) then
          sol%heads(:, next_output) = head
          next_output = next_output + 1
        end if
      end if
    end do
    allocate(net(steps), scale(steps))
    net = sol%budget(1, :) + sol%budget(2, :) + sol%budget(3, :) - sol%budget(4, :)
    scale = abs(sol%budget(1, :)) + abs(sol%budget(2, :)) + abs(sol%budget(3, :)) + abs(sol%budget(4, :))
    if (.not. within_balance(storage_per_m * fsum(head - m%initial_head_m) - dt * fsum(net), dt * fsum(scale))) then
      status = GW_BALANCE
      message = 'BalanceError: water balance failed over the full run'
    end if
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
