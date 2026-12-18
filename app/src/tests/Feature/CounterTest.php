<?php

namespace Tests\Feature;

use Illuminate\Foundation\Testing\DatabaseTransactions;
use Tests\TestCase;

class CounterTest extends TestCase
{
    use DatabaseTransactions;

    public function test_counter_can_be_read()
    {
        $this->getJson('/api/counter/count')->assertOk();
    }

    public function test_counter_has_a_numeric_value()
    {
        $response = $this->getJson('/api/counter/count');
        $response->assertJsonStructure(['value']);
        $this->assertIsNumeric($response->json('value'));
    }

    public function test_increment_returns_the_new_value()
    {
        $before = $this->getJson('/api/counter/count')->json('value');
        $response = $this->getJson('/api/counter/add')->assertOk();

        $this->assertEquals($before + 1, $response->json('value'));
    }

    public function test_increment_is_visible_on_the_next_read()
    {
        $response = $this->getJson('/api/counter/add');
        $response->assertJsonStructure(['value']);

        $this->assertEquals(
            $response->json('value'),
            $this->getJson('/api/counter/count')->assertOk()->json('value')
        );
    }
}
