package dev.artlatte.umvfx;

import io.lumine.mythic.bukkit.MythicBukkit;
import io.papermc.paper.datacomponent.DataComponentTypes;
import io.papermc.paper.datacomponent.item.Consumable;
import io.papermc.paper.datacomponent.item.consumable.ItemUseAnimation;
import io.papermc.paper.event.player.PlayerStopUsingItemEvent;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.TextColor;
import net.kyori.adventure.text.format.TextDecoration;
import org.bukkit.Bukkit;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.Sound;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.block.Action;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerItemConsumeEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;

import java.util.*;

/**
 * 시전 아이템: 우클릭을 누르고 있으면 1인칭 팔에 마법진이 감기는 차징 애니메이션(리소스팩 아이템 모델)이 재생되고,
 * 손을 떼면 충전량에 따라 MythicMobs 스킬을 발동한다.
 * 애니메이션은 클라이언트가 아이템 모델의 use_duration 으로 직접 그리므로 서버 명령어나 엔티티를 쓰지 않는다.
 */
public final class UmvfxCaster extends JavaPlugin implements Listener {

    record Caster(String id, String name, String itemModel, String skill, int minTicks, int fullTicks, int cooldownTicks) {}

    private final Map<String, Caster> casters = new LinkedHashMap<>();
    // MythicMobs 아이템 우클릭 → 스킬 (Crucible 없이 아이템 스킬 쓰기). key = MythicMobs 아이템 이름
    private record ItemSkill(String skill, int cooldownTicks) {}
    private final Map<String, ItemSkill> itemSkills = new LinkedHashMap<>();
    private final Map<String, Long> itemCooldown = new java.util.HashMap<>();
    private final Map<UUID, Long> cooldownUntil = new HashMap<>();
    private NamespacedKey idKey;

    @Override
    public void onEnable() {
        idKey = new NamespacedKey(this, "caster");
        saveDefaultConfig();
        loadCasters();
        getServer().getPluginManager().registerEvents(this, this);
        // 차징 중 피드백 (액션바 게이지 + 점점 높아지는 소리). 2틱마다.
        Bukkit.getScheduler().runTaskTimer(this, this::tickCharging, 2L, 2L);
        getLogger().info("Loaded " + casters.size() + " caster item(s): " + casters.keySet());
    }

    private void loadCasters() {
        reloadConfig();
        // 예전 config.yml 에 없는 새 항목(item-skills 등)은 jar 기본값에서 채워 넣고 저장
        getConfig().options().copyDefaults(true);
        saveConfig();
        casters.clear();
        ConfigurationSection root = getConfig().getConfigurationSection("casters");
        if (root == null) return;
        for (String id : root.getKeys(false)) {
            ConfigurationSection c = root.getConfigurationSection(id);
            if (c == null) continue;
            casters.put(id, new Caster(id,
                    c.getString("name", id),
                    c.getString("item-model", "umvfx:arcane_arm"),
                    c.getString("skill", ""),
                    c.getInt("min-charge-ticks", 16),
                    c.getInt("full-charge-ticks", 32),
                    c.getInt("cooldown-ticks", 40)));
        }
        itemSkills.clear();
        ConfigurationSection is = getConfig().getConfigurationSection("item-skills");
        if (is != null) {
            for (String type : is.getKeys(false)) {
                ConfigurationSection c = is.getConfigurationSection(type);
                if (c == null || c.getString("skill", "").isEmpty()) continue;
                itemSkills.put(type, new ItemSkill(c.getString("skill"), c.getInt("cooldown-ticks", 40)));
            }
        }
        getLogger().info("Item skills: " + itemSkills.keySet());
    }

    // ---------------- 아이템 ----------------
    public ItemStack createItem(Caster c) {
        ItemStack item = new ItemStack(Material.PAPER);
        ItemMeta meta = item.getItemMeta();
        meta.setItemModel(NamespacedKey.fromString(c.itemModel()));
        meta.setMaxStackSize(1);
        meta.displayName(Component.text(c.name(), TextColor.color(0xBFF4FF)).decoration(TextDecoration.ITALIC, false));
        meta.lore(List.of(
                Component.text("우클릭을 누르고 있으면 마법진이 팔에 감깁니다", NamedTextColor.GRAY).decoration(TextDecoration.ITALIC, false),
                Component.text("손을 떼면 발동: " + c.skill(), NamedTextColor.DARK_AQUA).decoration(TextDecoration.ITALIC, false)));
        meta.getPersistentDataContainer().set(idKey, PersistentDataType.STRING, c.id());
        item.setItemMeta(meta);
        // 우클릭을 누르고 있을 수 있게 '먹는 중' 상태를 쓰되, 애니메이션은 없음, 사실상 끝나지 않게 1시간
        item.setData(DataComponentTypes.CONSUMABLE, Consumable.consumable()
                .consumeSeconds(3600f)
                .animation(ItemUseAnimation.NONE)
                .hasConsumeParticles(false)
                .build());
        return item;
    }

    private Caster casterOf(ItemStack item) {
        if (item == null || !item.hasItemMeta()) return null;
        String id = item.getItemMeta().getPersistentDataContainer().get(idKey, PersistentDataType.STRING);
        return id == null ? null : casters.get(id);
    }

    // ---------------- 이벤트 ----------------
    @EventHandler
    public void onStopUsing(PlayerStopUsingItemEvent e) {
        Caster c = casterOf(e.getItem());
        if (c == null) return;
        Player p = e.getPlayer();
        int ticks = e.getTicksHeldFor();
        p.sendActionBar(Component.empty());
        if (ticks < c.minTicks()) {
            p.playSound(p.getLocation(), Sound.BLOCK_FIRE_EXTINGUISH, 0.5f, 1.6f);
            return;
        }
        long now = p.getWorld().getFullTime();
        Long until = cooldownUntil.get(p.getUniqueId());
        if (until != null && now < until) {
            p.sendActionBar(Component.text("재사용 대기 " + String.format("%.1f", (until - now) / 20.0) + "초", NamedTextColor.RED));
            return;
        }
        cooldownUntil.put(p.getUniqueId(), now + c.cooldownTicks());
        float power = Math.min(1f, (float) ticks / c.fullTicks());
        if (c.skill().isEmpty()) return;
        boolean ok = MythicBukkit.inst().getAPIHelper().castSkill(p, c.skill(), power);
        if (!ok) getLogger().warning("MythicMobs skill not cast (missing or blocked): " + c.skill());
    }

    // MythicMobs 아이템을 들고 우클릭 → config item-skills 에 등록된 스킬 시전 (쿨타임은 아이템별)
    @EventHandler
    public void onInteract(PlayerInteractEvent e) {
        if (e.getHand() != EquipmentSlot.HAND) return;
        if (e.getAction() != Action.RIGHT_CLICK_AIR && e.getAction() != Action.RIGHT_CLICK_BLOCK) return;
        if (itemSkills.isEmpty()) return;
        ItemStack item = e.getItem();
        if (item == null || item.getType().isAir()) return;
        String type;
        try { type = MythicBukkit.inst().getItemManager().getMythicTypeFromItem(item); }
        catch (Throwable t) { return; }
        if (type == null) return;
        ItemSkill is = itemSkills.get(type);
        if (is == null) return;
        Player p = e.getPlayer();
        long now = p.getWorld().getFullTime();
        String key = p.getUniqueId() + ":" + type;
        Long until = itemCooldown.get(key);
        if (until != null && now < until) {
            p.sendActionBar(Component.text("재사용 대기 " + String.format("%.1f", (until - now) / 20.0) + "초", NamedTextColor.RED));
            return;
        }
        itemCooldown.put(key, now + is.cooldownTicks());
        boolean ok = MythicBukkit.inst().getAPIHelper().castSkill(p, is.skill());
        if (!ok) getLogger().warning("MythicMobs skill not cast (missing or blocked): " + is.skill());
    }

    @EventHandler
    public void onConsume(PlayerItemConsumeEvent e) {
        if (casterOf(e.getItem()) != null) e.setCancelled(true);
    }

    @EventHandler
    public void onQuit(PlayerQuitEvent e) {
        cooldownUntil.remove(e.getPlayer().getUniqueId());
        String prefix = e.getPlayer().getUniqueId() + ":";
        itemCooldown.keySet().removeIf(k -> k.startsWith(prefix));
    }

    private void tickCharging() {
        for (Player p : Bukkit.getOnlinePlayers()) {
            if (!p.hasActiveItem()) continue;
            Caster c = casterOf(p.getActiveItem());
            if (c == null) continue;
            int t = p.getActiveItemUsedTime();
            float ratio = Math.min(1f, (float) t / c.fullTicks());
            int bars = Math.round(ratio * 20);
            TextColor col = t >= c.fullTicks() ? TextColor.color(0xFFFFFF) : t >= c.minTicks() ? TextColor.color(0x7FE8FF) : TextColor.color(0x3A6F80);
            p.sendActionBar(Component.text("|".repeat(bars), col).append(Component.text("|".repeat(20 - bars), NamedTextColor.DARK_GRAY)));
            if (t <= c.fullTicks() && t % 4 == 0) {
                p.playSound(p.getLocation(), Sound.BLOCK_AMETHYST_BLOCK_CHIME, 0.6f, 0.6f + ratio * 1.2f);
            }
            if (t == c.fullTicks() || t == c.fullTicks() + 1) {
                p.playSound(p.getLocation(), Sound.BLOCK_BEACON_POWER_SELECT, 0.7f, 1.8f);
            }
        }
    }

    // ---------------- 명령어 (관리용: 아이템 지급, 설정 다시 읽기) ----------------
    @Override
    public boolean onCommand(CommandSender sender, Command cmd, String label, String[] args) {
        if (args.length >= 1 && args[0].equalsIgnoreCase("reload")) {
            loadCasters();
            sender.sendMessage("UmvfxCaster reloaded: " + casters.keySet());
            return true;
        }
        if (args.length >= 2 && args[0].equalsIgnoreCase("give")) {
            Caster c = casters.get(args[1]);
            if (c == null) { sender.sendMessage("Unknown caster: " + args[1] + " " + casters.keySet()); return true; }
            Player target = args.length >= 3 ? Bukkit.getPlayerExact(args[2]) : (sender instanceof Player pl ? pl : null);
            if (target == null) { sender.sendMessage("Player not found"); return true; }
            target.getInventory().addItem(createItem(c));
            sender.sendMessage("Gave " + c.id() + " to " + target.getName());
            return true;
        }
        sender.sendMessage("/umvfx give <id> [player]  |  /umvfx reload    casters: " + casters.keySet());
        return true;
    }

    @Override
    public List<String> onTabComplete(CommandSender sender, Command cmd, String alias, String[] args) {
        if (args.length == 1) return List.of("give", "reload");
        if (args.length == 2 && args[0].equalsIgnoreCase("give")) return new ArrayList<>(casters.keySet());
        return null;
    }
}
