# A full-bright white beam inside a translucent cyan column.
summon minecraft:block_display ~ ~ ~ {Tags:["umvfx.annihilation.beam"],block_state:{Name:"minecraft:white_concrete"},transformation:{translation:[-0.75f,0f,-0.75f],left_rotation:[0f,0f,0f,1f],scale:[1.5f,72f,1.5f],right_rotation:[0f,0f,0f,1f]},brightness:{block:15,sky:15},view_range:3.0f,width:4.0f,height:74.0f,shadow_radius:0f}
summon minecraft:block_display ~ ~ ~ {Tags:["umvfx.annihilation.beam"],block_state:{Name:"minecraft:light_blue_stained_glass"},transformation:{translation:[-1.4f,0f,-1.4f],left_rotation:[0f,0f,0f,1f],scale:[2.8f,71.9f,2.8f],right_rotation:[0f,0f,0f,1f]},brightness:{block:15,sky:15},view_range:3.0f,width:4.0f,height:74.0f,shadow_radius:0f}
playsound minecraft:entity.warden.sonic_boom master @a[distance=..96] ~ ~ ~ 5 0.85
playsound minecraft:entity.generic.explode master @a[distance=..96] ~ ~ ~ 6 0.75
particle minecraft:explosion_emitter ~ ~2 ~ 0.7 0.25 0.7 0 4 force @a[distance=..112]
particle minecraft:end_rod ~ ~0.7 ~ 3 0.24 3 0.14 85 force @a[distance=..112]
execute if entity @s[tag=umvfx.annihilation.combat] as @e[type=#umvfx:annihilation_targets,distance=..24] run damage @s 40 minecraft:magic
