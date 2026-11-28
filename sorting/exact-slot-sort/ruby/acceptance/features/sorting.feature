Feature: Preserve unsigned keys while sorting in place
  A caller needs each timestamp or record ID back in unsigned order, including repetitions.

  Scenario Outline: Sort record IDs across the signed boundary
    Given unsigned keys "18446744073709551615, 8, 9223372036854775808, 0, 8"
    When I sort them with "<sorter>"
    Then the same array holds "0, 8, 8, 9223372036854775808, 18446744073709551615"

    Examples:
      | sorter                |
      | Exact Slot Sort       |
      | One Spill Sort        |
      | Twin Bucket Sort      |
      | Any Spacing Pair Sort |
      | Mean-Width Pair Sort  |

  Scenario: A concentrated cluster triggers comparison fallback
    Given unsigned keys "100, 2, 1, 0"
    When I sort them with "Mean-Width Pair Sort"
    Then the route is "collision_fallback"
    And the same array holds "0, 1, 2, 100"

  Scenario: A locally disordered pair is emitted in order
    Given unsigned keys "11, 0, 10"
    When I sort them with "Mean-Width Pair Sort"
    Then the route is "pairs"
    And the same array holds "0, 10, 11"

  @native
  Scenario: The optional compiled wrapper preserves the Ruby array contract
    Given unsigned keys "18446744073709551615, 8, 0, 8"
    When I sort them with the configured native Mean-Width wrapper
    Then the same array holds "0, 8, 8, 18446744073709551615"
