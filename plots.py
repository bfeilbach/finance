from math import ceil

# TODO it seems the caller is always doing the same thing to prepare `colors`, maybe absorb that functionality into this class?
# # in other words: accept the CategoryMapping (or even instantiate it here???) and use it here to construct `colors`
def bar(dataframe, ax, title, x, y, color):        
    dataframe.plot.bar(x=x, y=y, ax=ax, color=color, legend=False)

    ax.set_title(title, fontsize=10, fontweight='bold')
    ax.set_xlabel('')

    formatted_labels = dataframe[x]
    rotation = 15 if len(color) > 12 else 0
    ax.set_xticklabels(formatted_labels, rotation=rotation, ha='center', fontsize=9)
    ax.set_yticks([])

    # Label each bar
    for p in ax.patches:
        height = p.get_height()

        ax.text(
            x=p.get_x() + p.get_width() * 0.5,
            y=height + (ax.get_ylim()[1] * 0.01),
            s=str(ceil(height)),
            ha='center',
            va='bottom',
            fontsize=9,
            color='black'
        )
    
    # Account for text labels
    # TODO if there is ever a category with a negative sum, it wont appear, can account for that here
    ax.set_ylim(0, dataframe[y].max() * 1.1)
    
    return ax

# TODO this obv doesnt have x and y, like the call above. When I passed a dataframe that had a groupby() and sum() ran over it, the resulting sum isn't labeled, but can
# be inferred for bar graphs. Unsure which I'd like to support in the end, a single impl shuld be possible
# TODO specify Type between TransposedDf vs Df?
def bar2(df, ax, title, color, hatch_last_column=False):
    foo = df.plot.bar(ax=ax, color=color, legend=False)

    ax.set_title(title, fontsize=10, fontweight='bold')
    ax.set_xlabel('')

    # for multistatement, I want this to have the beginning month, ending month, and jan - IF its not too close to the other ones
    # ex:
    # [may 25, april 25]
    # [feb 25,                 oct 25]
    # [nov 24,     jan 25,     may 25]
    # [nov 24,     feb 25]
    # for single statement, having each day seems good so far? could try every other?
    formatted_labels = []
    for statement_end_date in df.index:
        if statement_end_date == df.index[0] or statement_end_date == df.index[-1] or statement_end_date.month == 1:
            formatted_labels.append(statement_end_date.strftime('%-m/%y'))
        else: # TODO more here, add an elif? Only do so after testing 12 statements?
            formatted_labels.append('')        

    ax.set_xticklabels(formatted_labels, rotation=0, ha='center', fontsize=9)
    ax.set_yticks([])

    # Label each bar
    for i, p in enumerate(ax.patches):
        height = p.get_height()

        ax.text(
            x=p.get_x() + p.get_width() * 0.5,
            y = height * 1.01,
            s=str(ceil(height)),
            ha='center',
            va='bottom',
            fontsize=9,
            color='black'
        )

    if hatch_last_column:
        ax.axvspan(
            xmin=p.get_x() - p.get_width() * .25,
            xmax=p.get_x() + p.get_width() + p.get_width() * .25,
            facecolor='gray',
            alpha=0.1,
            zorder=0,
            hatch='//',
            edgecolor='gray'
        )

    df_max = df.max()
    y_max = 100 if df_max == 0.0 else df_max # Prevent setting ax limits to (0, 0), which causes text at y=0 to appear in the center of the axes.
    ax.set_ylim(0, y_max * 1.1) # TODO this seems redundant, we get the calculated value above, then overwrite it here.
    
    return ax

# TODO update foo to something meaningful or have the caller perform pivoted_dataframe[foo] ?
def stacked_bar(pivoted_dataframe, foo, ax, title, color, hatch=False):
    pivoted_dataframe[foo].plot.bar(ax=ax, color=color, stacked=True, legend=True)

    ax.set_title(title, fontsize=10, fontweight='bold')
    ax.set_xlabel('')

    # TODO this could be passed in optionally - right now anything around the Date column breaks the generality of this method / couples to the contents of the df
    formatted_labels = [date.strftime('%m/%d') for date in pivoted_dataframe.index]
    ax.set_xticklabels(formatted_labels, rotation=0, ha='center', fontsize=9)
    ax.set_yticks([])

    # Label each bar
    for p in ax.patches:
        height = p.get_height()

        if height > 0:
            ax.text(
                x=p.get_x() + p.get_width() * 0.5,
                y=p.get_y() + (ax.get_ylim()[1] * 0.001),
                s=str(ceil(height)),
                ha='center',
                va='bottom',
                fontsize=9,
                color='black',
            )
    
    if hatch:
        xmin, xmax = ax.get_xlim()
        ax.axvspan(
            xmin=xmin,
            xmax=xmax,
            facecolor='gray',
            alpha=0.1,
            zorder=0,
            hatch='//',
            edgecolor='gray'
        )

    return ax

def barh(dataframe, ax, title, x, y, color):
    # TODO if no large transactions (more likely in RecentActivity) then `[]` will be passed for colors, which errors
    # this can be improved, some of this method can be ran still, to remove xticks, etc...
    # also standardize this if more than one method in this class could benefit from it
    if dataframe.empty:
        return

    dataframe.plot.barh(x=x, y=y, ax=ax, color=color, legend=False)

    ax.set_ylabel('')
    ax.set_title(title, fontsize=10, fontweight='bold')
    ax.set_xticks([])
    ax.tick_params(axis='y', labelsize=9)

    # Label each bar
    for p in ax.patches:
        width = p.get_width()

        ax.text(
            x=width + (ax.get_xlim()[1] * 0.01), # slightly to the right of the bar
            y=p.get_y() + p.get_height() * 0.5,
            s=str(ceil(width)),
            ha='left',
            va='center',
            fontsize=9,
            color='black'
        )
    
    # Account for text / prevent text clipping
    ax.set_xlim(0, dataframe[y].max() * 1.15)

    return ax